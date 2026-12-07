SUBDIRS := $(sort $(wildcard [0-9][0-9]-*))
ifeq ($(shell uname -s),Linux)
BUILD_DIRS := $(SUBDIRS)
else
BUILD_DIRS := $(filter-out 12-huge-pages,$(SUBDIRS))
endif
.PHONY: all clean $(SUBDIRS)
all: $(BUILD_DIRS)
$(SUBDIRS):
	$(MAKE) -C $@
clean:
	@for dir in $(SUBDIRS); do $(MAKE) -C $$dir clean || exit; done
