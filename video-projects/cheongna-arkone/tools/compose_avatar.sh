#!/bin/bash
# 위 영상(1080x1020) + 아래 수정이(아바타 원본 1080x1920 의 150~1050줄) → 1080x1920 송도평당 아바타판
# usage: compose_avatar.sh <film_top.mp4> <avatar.mp4> <mix.wav> <out.mp4>
set -e
ffmpeg -v error -y -i "$1" -i "$2" -i "$3" -filter_complex \
 "[1:v]fps=30,crop=1080:900:0:150,format=yuv420p[av];\
  [0:v]format=yuv420p[top];\
  [top][av]vstack=inputs=2,format=yuv420p[v];\
  [v]drawbox=x=0:y=1018:w=1080:h=2:color=0xE8C27A@0.55:t=fill[vo]" \
 -map "[vo]" -map 2:a -c:v libx264 -preset medium -crf 18 -c:a aac -b:a 192k -shortest -movflags +faststart "$4"
