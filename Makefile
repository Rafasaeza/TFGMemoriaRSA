# Makefile to build the TFG on Unix-like environments (Linux, macOS, WSL)
.PHONY: all clean install

all:
	@chmod +x build.sh
	@./build.sh

clean:
	@chmod +x build.sh
	@./build.sh clean

install:
	@chmod +x build.sh
	@./build.sh --install
