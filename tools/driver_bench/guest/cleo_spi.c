// SPDX-License-Identifier: GPL-2.0
// Test harness, not a driver under test: the four GPIO lines of a stock spi-gpio controller, and the SPI device on it.
// spi-gpio waits for nothing, so this GPIO chip holds every line change until the simulated chip has seen it:
//   read  /dev/cleo-spi  "E <ns> <sck|mosi|cs> <level>"        write  "<n> <miso>"   n = changes worked through
// The device is chosen with /sys/module/cleo_spi/parameters/dev: at25, fm25, mcp3008, mcp3550-50 or none.
#include <linux/gpio/driver.h>
#include <linux/gpio/machine.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/platform_device.h>
#include <linux/poll.h>
#include <linux/property.h>
#include <linux/spi/spi.h>
#include <linux/spi/spi_gpio.h>

#define BUS 7
enum { SCK, MOSI, MISO, CS, LINES };
static const char * const names[LINES] = { "sck", "mosi", "miso", "cs" };

static DECLARE_WAIT_QUEUE_HEAD(to_bridge);
static DECLARE_WAIT_QUEUE_HEAD(to_driver);
static DEFINE_SPINLOCK(lock);
static int level[LINES] = { 0, 0, 1, 1 };
static bool open_, pending;
static u64 when;
static int which;
static unsigned int seq, acked;

static int line_set(struct gpio_chip *gc, unsigned int off, int v)
{
	v = !!v;
	if (off == MISO || level[off] == v)
		return 0;
	spin_lock(&lock);
	level[off] = v;
	when = ktime_get_ns();
	which = off;
	seq++;
	pending = true;
	spin_unlock(&lock);
	if (!open_)
		return 0;
	wake_up(&to_bridge);
	if (!wait_event_timeout(to_driver, READ_ONCE(acked) == seq || !open_, 10 * HZ))
		pr_err("cleo_spi: no answer from the simulated chip\n");
	return 0;
}

static int line_get(struct gpio_chip *gc, unsigned int off)
{
	return READ_ONCE(level[off]);
}

static int line_dir(struct gpio_chip *gc, unsigned int off)
{
	return off == MISO ? GPIO_LINE_DIRECTION_IN : GPIO_LINE_DIRECTION_OUT;
}

static int line_in(struct gpio_chip *gc, unsigned int off)
{
	return off == MISO ? 0 : -EINVAL;
}

static struct gpio_chip chip = {
	.label = "cleo-spi", .owner = THIS_MODULE, .base = -1, .ngpio = LINES, .names = names, .can_sleep = true,
	.get_direction = line_dir, .direction_input = line_in, .direction_output = line_set, .get = line_get,
	.set = line_set,
};

static int br_open(struct inode *i, struct file *f)
{
	acked = seq;
	pending = false;
	open_ = true;
	return 0;
}

static int br_release(struct inode *i, struct file *f)
{
	open_ = false;
	wake_up(&to_driver);
	return 0;
}

static ssize_t br_read(struct file *f, char __user *buf, size_t n, loff_t *pos)
{
	char s[64];
	int len;

	if (wait_event_interruptible(to_bridge, READ_ONCE(pending)))
		return -ERESTARTSYS;
	spin_lock(&lock);
	len = scnprintf(s, sizeof(s), "E %llu %s %d\n", when, names[which], level[which]);
	pending = false;
	spin_unlock(&lock);
	if (n < len)
		return -EINVAL;
	return copy_to_user(buf, s, len) ? -EFAULT : len;
}

static ssize_t br_write(struct file *f, const char __user *buf, size_t n, loff_t *pos)
{
	char s[32] = { 0 };
	unsigned int k, miso;

	if (n >= sizeof(s) || copy_from_user(s, buf, n))
		return -EINVAL;
	if (sscanf(s, "%u %u", &k, &miso) != 2)
		return -EINVAL;
	WRITE_ONCE(level[MISO], !!miso);
	smp_store_release(&acked, k);
	wake_up(&to_driver);
	return n;
}

static __poll_t br_poll(struct file *f, poll_table *t)
{
	poll_wait(f, &to_bridge, t);
	return EPOLLOUT | (READ_ONCE(pending) ? EPOLLIN : 0);
}

static const struct file_operations br_ops = {
	.owner = THIS_MODULE, .open = br_open, .release = br_release, .read = br_read, .write = br_write, .poll = br_poll,
};
static struct miscdevice br = { .minor = MISC_DYNAMIC_MINOR, .name = "cleo-spi", .fops = &br_ops };

static struct gpiod_lookup_table spi_lines = {
	.dev_id = "spi_gpio.7",
	.table = {
		GPIO_LOOKUP("cleo-spi", SCK, "sck", GPIO_ACTIVE_HIGH),
		GPIO_LOOKUP("cleo-spi", MOSI, "mosi", GPIO_ACTIVE_HIGH),
		GPIO_LOOKUP("cleo-spi", MISO, "miso", GPIO_ACTIVE_HIGH),
		GPIO_LOOKUP_IDX("cleo-spi", CS, "cs", 0, GPIO_ACTIVE_HIGH),
		{ }
	},
};
static struct platform_device *spi_dev;

// ---- the device on the bus
static const struct property_entry at25_props[] = {
	PROPERTY_ENTRY_U32("size", 128), PROPERTY_ENTRY_U32("pagesize", 16), PROPERTY_ENTRY_U32("address-width", 24), { }
};
static const struct property_entry fm25_props[] = { PROPERTY_ENTRY_STRING("compatible", "cypress,fm25"), { } };
static const struct software_node at25_node = { .properties = at25_props };
static const struct software_node fm25_node = { .properties = fm25_props };
static struct spi_device *part;
static char part_name[SPI_NAME_SIZE] = "none";

static int is_ctlr(struct device *d, const void *data)
{
	return d->class && !strcmp(d->class->name, "spi_master");
}

static int dev_set(const char *val, const struct kernel_param *kp)
{
	struct spi_board_info info = { .max_speed_hz = 100000, .mode = SPI_MODE_0 };
	struct device *d;

	if (part)
		spi_unregister_device(part);
	part = NULL;
	strscpy(part_name, "none", sizeof(part_name));
	strscpy(info.modalias, val, sizeof(info.modalias));
	strim(info.modalias);
	if (!strcmp(info.modalias, "none"))
		return 0;
	if (!spi_dev)
		return -ENODEV;
	if (!strcmp(info.modalias, "at25"))
		info.swnode = &at25_node;
	if (!strcmp(info.modalias, "fm25"))
		info.swnode = &fm25_node;
	d = device_find_child(&spi_dev->dev, NULL, is_ctlr);
	if (!d)
		return -ENODEV;
	part = spi_new_device(container_of(d, struct spi_controller, dev), &info);
	put_device(d);
	if (!part)
		return -EIO;
	strscpy(part_name, info.modalias, sizeof(part_name));
	return 0;
}

static int dev_get(char *buf, const struct kernel_param *kp)
{
	return sysfs_emit(buf, "%s\n", part_name);
}

static const struct kernel_param_ops dev_ops = { .set = dev_set, .get = dev_get };
module_param_cb(dev, &dev_ops, NULL, 0644);
MODULE_PARM_DESC(dev, "device on the bus: at25, fm25, mcp3008, mcp3550-50, none");

static int __init spi_glue_init(void)
{
	struct spi_gpio_platform_data pd = { .num_chipselect = 1 };
	int err = gpiochip_add_data(&chip, NULL);

	if (err)
		return err;
	err = misc_register(&br);
	if (err)
		goto no_misc;
	gpiod_add_lookup_table(&spi_lines);
	spi_dev = platform_device_register_data(NULL, "spi_gpio", BUS, &pd, sizeof(pd));
	if (!IS_ERR(spi_dev))
		return 0;
	err = PTR_ERR(spi_dev);
	spi_dev = NULL;
	gpiod_remove_lookup_table(&spi_lines);
	misc_deregister(&br);
no_misc:
	gpiochip_remove(&chip);
	return err;
}

static void __exit spi_glue_exit(void)
{
	if (part)
		spi_unregister_device(part);
	platform_device_unregister(spi_dev);
	gpiod_remove_lookup_table(&spi_lines);
	misc_deregister(&br);
	gpiochip_remove(&chip);
}

module_init(spi_glue_init);
module_exit(spi_glue_exit);
MODULE_DESCRIPTION("Cleo driver bench: GPIO lines of spi-gpio, each edge held until the chip has answered");
MODULE_LICENSE("GPL");
