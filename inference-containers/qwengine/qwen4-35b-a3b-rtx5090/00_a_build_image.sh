#!/bin/bash
source ../../../commonScripts/lib.sh
docker build -t qwengine:latest -f Dockerfile /home/nuno/dev/third_party/qwengine
