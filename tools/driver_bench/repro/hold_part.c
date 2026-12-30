// SPDX-License-Identifier: GPL-2.0
// Repro of finding 1 without Cleo and without the bridge: two GPIO lines with one I2C part on them, all in the kernel,
// so the stock i2c-gpio runs at its own speed (udelay 5 us, about 100 kHz) and with its own timeout (100 ms).
//   part=24c02   256 bytes; stores a write at the STOP, as the data sheet says, or byte by byte with at_ack=1
//   part=ds1307  registers; stores each byte at its ACK
//   echo <ms> > /sys/module/hold_part/parameters/hold    once, SCL stays low after the ACK of byte number `after`,
//                                                        or already in its ACK slot with in_ack=1
// /sys/kernel/debug/hold_part/edges: every change of the lines with its time and who made it; mem: the part's bytes
#include <linux/debugfs.h>
#include <linux/gpio/driver.h>
#include <linux/gpio/machine.h>
#include <linux/hrtimer.h>
#include <linux/module.h>
#include <linux/platform_data/i2c-gpio.h>
#include <linux/platform_device.h>
#include <linux/seq_file.h>
#include <linux/vmalloc.h>

#define BUS 8
#define LOG 20000
enum { SDA, SCL };

static char *part = "24c02";
module_param(part, charp, 0444);
static int at_ack, udelay, timeout_ms, after = 1, in_ack;
module_param(at_ack, int, 0444);
module_param(udelay, int, 0444);			// 0: what i2c-gpio takes by itself
module_param(timeout_ms, int, 0444);
module_param(after, int, 0644);
module_param(in_ack, int, 0644);

static DEFINE_SPINLOCK(lock);
static struct hrtimer release;
static bool m[2] = { 1, 1 }, holding, sda_low;		// the driver's lines (1 = released), what the part pulls low
static bool was[2] = { 1, 1 };
static int hold_ms;
static u8 mem[256], page[256], shift, addr;
static int size, bits, nbyte, npage, ptr;
static bool on, sending, first_is_ptr;
static unsigned int nlow;				// how often the driver read SCL as low

struct ev { u64 ns; char what[24]; u8 scl, sda, mscl, msda; unsigned int nlow; };
static struct ev *evs;
static int nev;

static void note(const char *what)
{
	struct ev *e = &evs[nev];

	if (nev == LOG)
		return;
	nev++;
	e->ns = ktime_get_ns();
	strscpy(e->what, what, sizeof(e->what));
	e->scl = m[SCL] && !holding;
	e->sda = m[SDA] && !sda_low;
	e->mscl = m[SCL];
	e->msda = m[SDA];
	e->nlow = nlow;
}

static void store(void)
{
	int k;

	for (k = 0; k < npage; k++)
		mem[(ptr + k) % size] = page[k];
	ptr = (ptr + npage) % size;
	npage = 0;
}

static void byte_in(void)
{
	char s[24];

	snprintf(s, sizeof(s), "part takes %02x", shift);
	note(s);
	nbyte++;
	if (nbyte == 1) {
		on = shift >> 1 == addr;
		sending = on && shift & 1;
		first_is_ptr = true;
	} else if (first_is_ptr) {
		ptr = shift % size;
		first_is_ptr = false;
	} else {
		page[npage++ % sizeof(page)] = shift;
		if (at_ack)
			store();
	}
}

static void hold_now(void)
{
	holding = true;
	hrtimer_start(&release, ms_to_ktime(hold_ms), HRTIMER_MODE_REL);
	hold_ms = 0;
	note("part holds SCL");
}

// what the part does when the lines change
static void changed(void)
{
	bool scl = m[SCL] && !holding, sda = m[SDA] && !sda_low;

	if (scl && was[SCL] && sda != was[SDA]) {
		note(sda ? "STOP" : "START");
		if (sda && on)
			store();
		npage = 0;
		on = !sda;
		bits = nbyte = 0;
		sending = false;
	} else if (scl && !was[SCL] && on) {
		if (bits < 8 && !sending)
			shift = shift << 1 | sda;
		if (bits == 8 && sending && nbyte > 1 && sda)
			on = false;					// NACK of the last byte read
		bits++;
	} else if (!scl && was[SCL] && on) {
		if (bits == 8 && !sending)
			byte_in();
		if (bits == 8) {
			sda_low = on && (!sending || nbyte == 1);	// ACK
			if (hold_ms && in_ack && nbyte == after && !sending)
				hold_now();
		} else if (bits == 9) {
			bits = 0;
			sda_low = false;
			if (sending)
				nbyte += nbyte == 1 ? 1 : 0;
			if (hold_ms && !in_ack && nbyte == after && !sending)
				hold_now();
		}
		if (sending && nbyte > 1 && bits < 8) {
			if (!bits) {
				shift = mem[ptr];
				ptr = (ptr + 1) % size;
			}
			sda_low = !(shift >> (7 - bits) & 1);
		}
	}
	was[SCL] = m[SCL] && !holding;
	was[SDA] = m[SDA] && !sda_low;
}

static enum hrtimer_restart let_go(struct hrtimer *t)
{
	unsigned long f;

	spin_lock_irqsave(&lock, f);
	holding = false;
	note("part lets SCL go");
	changed();
	spin_unlock_irqrestore(&lock, f);
	return HRTIMER_NORESTART;
}

static void drive(unsigned int line, bool v)
{
	unsigned long f;

	spin_lock_irqsave(&lock, f);
	if (m[line] != v) {
		m[line] = v;
		note(line == SCL ? (v ? "driver: SCL 1" : "driver: SCL 0") : (v ? "driver: SDA 1" : "driver: SDA 0"));
		changed();
	}
	spin_unlock_irqrestore(&lock, f);
}

static int g_out(struct gpio_chip *gc, unsigned int line, int v) { drive(line, !!v); return 0; }
static int g_in(struct gpio_chip *gc, unsigned int line) { drive(line, 1); return 0; }
static int g_dir(struct gpio_chip *gc, unsigned int line)
{
	return m[line] ? GPIO_LINE_DIRECTION_IN : GPIO_LINE_DIRECTION_OUT;
}

static int g_get(struct gpio_chip *gc, unsigned int line)
{
	unsigned long f;
	int v;

	spin_lock_irqsave(&lock, f);
	v = line == SCL ? m[SCL] && !holding : m[SDA] && !sda_low;
	nlow += line == SCL && !v;
	spin_unlock_irqrestore(&lock, f);
	return v;
}

static struct gpio_chip chip = {	// no owner: hold_exit removes its user, i2c-gpio, first
	.label = "hold-part", .base = -1, .ngpio = 2, .get_direction = g_dir,
	.direction_input = g_in, .direction_output = g_out, .get = g_get, .set = g_out,
};
static struct gpiod_lookup_table lines = {
	.dev_id = "i2c-gpio.8",
	.table = {
		GPIO_LOOKUP("hold-part", SDA, "sda", GPIO_ACTIVE_HIGH | GPIO_OPEN_DRAIN),
		GPIO_LOOKUP("hold-part", SCL, "scl", GPIO_ACTIVE_HIGH | GPIO_OPEN_DRAIN),
		{ }
	},
};
static struct platform_device *bus;
static struct dentry *dir;

static int hold_set(const char *val, const struct kernel_param *kp)
{
	unsigned long f;
	int ms, err = kstrtoint(val, 0, &ms);

	if (err)
		return err;
	spin_lock_irqsave(&lock, f);
	nev = nlow = 0;						// a new log for each try
	hold_ms = ms;
	spin_unlock_irqrestore(&lock, f);
	return 0;
}
static const struct kernel_param_ops hold_ops = { .set = hold_set };
module_param_cb(hold, &hold_ops, NULL, 0200);

static int edges_show(struct seq_file *s, void *p)
{
	int k;

	for (k = 0; k < nev; k++)
		seq_printf(s, "%llu %d %d %d %d %u %s\n", evs[k].ns, evs[k].scl, evs[k].sda, evs[k].mscl, evs[k].msda,
			   evs[k].nlow, evs[k].what);
	return 0;
}
DEFINE_SHOW_ATTRIBUTE(edges);

static int mem_show(struct seq_file *s, void *p)
{
	seq_printf(s, "%*phN\n", size > 64 ? 64 : size, mem);
	for (int k = 64; k < size; k += 64)
		seq_printf(s, "%64phN\n", mem + k);
	return 0;
}
DEFINE_SHOW_ATTRIBUTE(mem);

static int __init hold_init(void)
{
	static const u8 clock[8] = { 0x56, 0x34, 0x12, 0x04, 0x30, 0x12, 0x26, 0 };	// 2026-12-30 12:34:56
	struct i2c_gpio_platform_data pd = { .udelay = udelay, .timeout = msecs_to_jiffies(timeout_ms) };
	int k, err;

	if (!strcmp(part, "ds1307")) {
		addr = 0x68;
		size = 64;
		at_ack = 1;
		memcpy(mem, clock, sizeof(clock));
	} else {
		addr = 0x50;
		size = 256;
		for (k = 0; k < size; k++)
			mem[k] = k;
	}
	evs = vcalloc(LOG, sizeof(*evs));
	if (!evs)
		return -ENOMEM;
	hrtimer_setup(&release, let_go, CLOCK_MONOTONIC, HRTIMER_MODE_REL);
	err = gpiochip_add_data(&chip, NULL);
	if (err)
		goto no_chip;
	gpiod_add_lookup_table(&lines);
	bus = platform_device_register_data(NULL, "i2c-gpio", BUS, &pd, sizeof(pd));
	if (IS_ERR(bus)) {
		err = PTR_ERR(bus);
		goto no_bus;
	}
	dir = debugfs_create_dir("hold_part", NULL);
	debugfs_create_file("edges", 0400, dir, NULL, &edges_fops);
	debugfs_create_file("mem", 0400, dir, NULL, &mem_fops);
	return 0;
no_bus:
	gpiod_remove_lookup_table(&lines);
	gpiochip_remove(&chip);
no_chip:
	vfree(evs);
	return err;
}

static void __exit hold_exit(void)
{
	debugfs_remove(dir);
	platform_device_unregister(bus);
	gpiod_remove_lookup_table(&lines);
	gpiochip_remove(&chip);
	hrtimer_cancel(&release);
	vfree(evs);
}

module_init(hold_init);
module_exit(hold_exit);
MODULE_DESCRIPTION("Repro: an I2C part that holds SCL once");
MODULE_LICENSE("GPL");
