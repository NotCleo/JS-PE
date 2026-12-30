// SPDX-License-Identifier: GPL-2.0
// Test harness, not a driver under test: names two gpio-sim lines as the SDA and SCL of a stock i2c-gpio adapter.
#include <linux/gpio/machine.h>
#include <linux/jiffies.h>
#include <linux/module.h>
#include <linux/platform_data/i2c-gpio.h>
#include <linux/platform_device.h>

#define BUS 7

static int udelay = 100;
module_param(udelay, int, 0444);
MODULE_PARM_DESC(udelay, "half bit of i2c-gpio in us");
static int timeout_ms = 1000;
module_param(timeout_ms, int, 0444);
MODULE_PARM_DESC(timeout_ms, "adapter timeout: longest clock stretch");

static struct gpiod_lookup_table i2c_lines = {
	.dev_id = "i2c-gpio.7",
	.table = {
		GPIO_LOOKUP("cleo-i2c", 0, "sda", GPIO_ACTIVE_HIGH | GPIO_OPEN_DRAIN),
		GPIO_LOOKUP("cleo-i2c", 1, "scl", GPIO_ACTIVE_HIGH | GPIO_OPEN_DRAIN),
		{ }
	},
};
static struct platform_device *i2c_dev;

static int __init glue_init(void)
{
	struct i2c_gpio_platform_data pd = { .udelay = udelay, .timeout = msecs_to_jiffies(timeout_ms) };

	gpiod_add_lookup_table(&i2c_lines);
	i2c_dev = platform_device_register_data(NULL, "i2c-gpio", BUS, &pd, sizeof(pd));
	if (IS_ERR(i2c_dev)) {
		gpiod_remove_lookup_table(&i2c_lines);
		return PTR_ERR(i2c_dev);
	}
	return 0;
}

static void __exit glue_exit(void)
{
	platform_device_unregister(i2c_dev);
	gpiod_remove_lookup_table(&i2c_lines);
}

module_init(glue_init);
module_exit(glue_exit);
MODULE_DESCRIPTION("Cleo driver bench: i2c-gpio on gpio-sim lines");
MODULE_LICENSE("GPL");
