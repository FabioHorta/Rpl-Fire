CONTIKI_PROJECT = root-node sensor-node
all: $(CONTIKI_PROJECT)

CONTIKI ?= ../..
include $(CONTIKI)/Makefile.include
