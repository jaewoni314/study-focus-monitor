#!/usr/bin/env bash
# YOLOv4-tiny 모델 파일을 프로젝트 폴더에 내려받는다.
set -euo pipefail
cd "$(dirname "$0")"

curl -fL -o yolov4-tiny.weights https://github.com/AlexeyAB/darknet/releases/download/yolov4/yolov4-tiny.weights
curl -fL -o yolov4-tiny.cfg https://raw.githubusercontent.com/AlexeyAB/darknet/master/cfg/yolov4-tiny.cfg
curl -fL -o coco.names https://raw.githubusercontent.com/AlexeyAB/darknet/master/data/coco.names
