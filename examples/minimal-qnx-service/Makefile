CC = qcc
QNX_VARIANT ?= gcc_ntoaarch64le
CFLAGS += -V$(QNX_VARIANT) -Wall -Wextra -Werror

all: qnx-channel-demo

qnx-channel-demo: main.c
	$(CC) $(CFLAGS) -o $@ $<

clean:
	rm -f qnx-channel-demo
.PHONY: all clean
