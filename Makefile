.PHONY: install build clean check upload-test upload

install:
	/bin/bash ./run.sh install

build:
	/bin/bash ./run.sh build

clean:
	/bin/bash ./run.sh clean

check:
	/bin/bash ./run.sh check

upload-test:
	/bin/bash ./run.sh upload-test

upload:
	/bin/bash ./run.sh upload

