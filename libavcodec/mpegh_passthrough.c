/**
 * @file
 * MPEG-H 3D mhm1 passthrough decoder
 */

#include "config.h"
#include "libavutil/attributes.h"
#include "libavutil/channel_layout.h"
#include "libavutil/frame.h"
#include "libavutil/internal.h"
#include "libavutil/samplefmt.h"
#include "libavutil/dict.h"
#include "avcodec.h"
#include "decode.h"
#include "internal.h"
#include <unistd.h>

// Decoder initialyze
static av_cold int mpegh_passthrough_decode_init(AVCodecContext *avctx) {
  // provide sample format
  avctx->sample_fmt = avctx->codec->sample_fmts[0];
  return 0;
}

// Decoder close
static av_cold int mpegh_passthrough_decode_end(AVCodecContext *avctx) {
  return 0;
}

// Decode frame process
static int mpegh_passthrough_decode_frame(AVCodecContext *avctx, void *data, int *got_frame_ptr, AVPacket *avpkt) {
  ff_get_buffer(avctx,data,0);
  *got_frame_ptr = 1;
  return avpkt->size;
}

AVCodec ff_mpegh_passthrough_decoder = {
    .name             = "mpegh",
    .long_name        = NULL_IF_CONFIG_SMALL("MPEG-H mhm1 bitstream"),
    .type             = AVMEDIA_TYPE_AUDIO,
    .id               = AV_CODEC_ID_MPEGH,
    .init             = mpegh_passthrough_decode_init,
    .close            = mpegh_passthrough_decode_end,
    .decode           = mpegh_passthrough_decode_frame,
    .sample_fmts      = (const enum AVSampleFormat[]){
                         AV_SAMPLE_FMT_FLTP,
                         AV_SAMPLE_FMT_NONE },
};


