CONTIKI_PROJECT = root-node sensor-node
all: $(CONTIKI_PROJECT)

# Variantes para as experiencias (definidas antes do Makefile.include):
#   make TARGET=cooja OF=of0       -> funcao objetivo OF0 (por omissao: MRHOF)
#   make TARGET=cooja OF=of0fixo   -> OF0 com passo fixo (so conta saltos);
#                                     so funciona com MOP=storing (ver project-conf.h)
#   make TARGET=cooja MOP=storing  -> RPL Classic em modo storing
#                                     (por omissao: RPL Lite, non-storing)
ifeq ($(OF),of0)
  CFLAGS += -DRPL_FIRE_OF0=1
endif
ifeq ($(OF),of0fixo)
  CFLAGS += -DRPL_FIRE_OF0=1 -DRPL_FIRE_OF0_FIXO=1
endif
# make TARGET=cooja SAIR=60 -> o no desiste da DAG 60 s depois de perder o pai
#                             (por omissao 5 min; so RPL Lite)
ifneq ($(SAIR),)
  CFLAGS += -DRPL_CONF_DELAY_BEFORE_LEAVING="($(SAIR)*CLOCK_SECOND)"
endif
ifeq ($(MOP),storing)
  MAKE_ROUTING = MAKE_ROUTING_RPL_CLASSIC
  CFLAGS += -DRPL_FIRE_STORING=1
endif

CONTIKI ?= ../..
include $(CONTIKI)/Makefile.include
