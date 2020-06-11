extern "C" {
#include "libavformat/avformat.h"
}

int main() {
  // Initialize an AVIOContext using our custom read and seek operations.  Don't
  // keep pointers to the buffer since FFmpeg may reallocate it on the fly.  It
  // will be cleaned up
  constexpr int kBufferSize = 32*1024;
  auto* format_context = avformat_alloc_context();
  auto* avio_context = avio_alloc_context(
      static_cast<unsigned char*>(av_malloc(kBufferSize)), kBufferSize, 0,
      nullptr, nullptr, nullptr, nullptr);

  // Ensure FFmpeg only tries to seek on resources we know to be seekable.
  avio_context->seekable = AVIO_SEEKABLE_NORMAL;

  // Ensure writing is disabled.
  avio_context->write_flag = 0;

  // Tell the format context about our custom IO context.  avformat_open_input()
  // will set the AVFMT_FLAG_CUSTOM_IO flag for us, but do so here to ensure an
  // early error state doesn't cause FFmpeg to free our resources in error.
  format_context->flags |= AVFMT_FLAG_CUSTOM_IO;

  // Enable fast, but inaccurate seeks for MP3.
  format_context->flags |= AVFMT_FLAG_FAST_SEEK;

  // Ensures we can read out various metadata bits like vp8 alpha.
  format_context->flags |= AVFMT_FLAG_KEEP_SIDE_DATA;

  // Ensures format parsing errors will bail out. From an audit on 11/2017, all
  // instances were real failures. Solves bugs like http://crbug.com/710791.
  format_context->error_recognition |= AV_EF_EXPLODE;

  format_context->pb = avio_context;

  avformat_open_input(&format_context, nullptr, nullptr, nullptr);
  avformat_find_stream_info(format_context, nullptr);

  AVPacket packet;
  while (av_read_frame(format_context, &packet) >= 0) {
    av_packet_unref(&packet);
  }

  av_interleaved_write_frame(format_context, &packet);
  return 0;
}
