#pragma once

#include "ReaperExt_include_in_plug_hdr.h"

enum EControlTags
{
  kCtrlTagText = 0,
  kNumCtrlTags
};

using namespace iplug;
using namespace igraphics;

class ReaperExtTemplate : public ReaperExtBase
{
public:
  ReaperExtTemplate(reaper_plugin_info_t* pRec);
  void OnIdle() override;

private:
  void UpdateTrackCount(bool force); // refresh the track count label (if changed or forced)

  int mPrevTrackCount = -1;
};
