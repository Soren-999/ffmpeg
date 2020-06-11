#!/bin/bash -x

set -e -o pipefail

ROOT_DIR=$PWD
BUILD_DIR=$ROOT_DIR/build
PTHREAD_FLAGS='-s USE_PTHREADS=1'
export CFLAGS=$PTHREAD_FLAGS
export CPPFLAGS=$PTHREAD_FLAGS
export LDFLAGS=$PTHREAD_FLAGS

clean_up() {
  rm -rf $BUILD_DIR
}

configure_ffmpeg() {
  emconfigure ./configure \
    --arch=i686 \
    --enable-gpl \
    --enable-cross-compile \
    --disable-x86asm \
    --disable-inline-asm \
    --disable-doc \
    --disable-stripping \
    --disable-everything \
    --disable-all \
    --enable-ffmpeg \
    --enable-muxer=mov \
    --enable-demuxer=mov \
    --enable-protocol=file \
    --enable-avcodec \
    --enable-avformat \
    --enable-avutil \
    --disable-debug \
    --disable-bzlib \
    --disable-error-resilience \
    --disable-iconv \
    --disable-lzo \
    --disable-network \
    --disable-schannel \
    --disable-sdl2 \
    --disable-symver \
    --disable-xlib \
    --disable-zlib \
    --disable-securetransport \
    --disable-faan \
    --disable-alsa \
    --disable-autodetect \
    --optflags=-Oz \
    --extra-cflags=-Qunused-arguments \
    --extra-cflags="-Wno-deprecated-declarations -Wno-pointer-sign -Wno-implicit-int-float-conversion -Wno-switch -Wno-parentheses" \
    --prefix=$BUILD_DIR \
    --nm="llvm-nm -g" \
    --ar=emar \
    --as=llvm-as \
    --ranlib=llvm-ranlib-9 \
    --cc=emcc \
    --cxx=em++ \
    --objcc=emcc \
    --dep-cc=emcc
}

make_ffmpeg() {
  emmake make clean
  emmake make -j64
}

build_ffmpegjs() {
  emcc \
    -I. -I./fftools -I$BUILD_DIR/include \
    -Llibavcodec -Llibavformat -Llibavutil \
    -Qunused-arguments -Oz \
    -o $2 mux_demux_methods.cc \
    -lavcodec -lavformat -lavutil  \
    -Wno-deprecated-declarations -Wno-pointer-sign -Wno-implicit-int-float-conversion -Wno-switch -Wno-parentheses \
    --pre-js javascript/prepend.js \
    --post-js javascript/post.js \
    -s USE_SDL=0 \
    $PTHREAD_FLAGS \
    -s INVOKE_RUN=0 \
    -s PTHREAD_POOL_SIZE=8 \
    -s PROXY_TO_PTHREAD=1 \
    -s SINGLE_FILE=$1 \
    -s EXPORTED_FUNCTIONS="[_main, _proxy_main]" \
    -s EXTRA_EXPORTED_RUNTIME_METHODS="[cwrap, FS, getValue, setValue]" \
    -s TOTAL_MEMORY=1065353216 \
    -std=c++11
}

main() {
  clean_up
  configure_ffmpeg
  make_ffmpeg
  build_ffmpegjs 0 ffmpeg-core.js
}

main "$@"

