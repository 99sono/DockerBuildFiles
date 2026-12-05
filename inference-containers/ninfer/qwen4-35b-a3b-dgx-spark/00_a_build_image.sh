#!/bin/bash
source ../../../commonScripts/lib.sh
docker build -f Dockerfile -t ninfer:dgx-spark /home/sono99/dev/thirdparty/ninfer
