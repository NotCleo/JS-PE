obj-m := cleo_glue.o cleo_spi.o
all:
	$(MAKE) -C /lib/modules/$(shell uname -r)/build M=$(CURDIR) modules
