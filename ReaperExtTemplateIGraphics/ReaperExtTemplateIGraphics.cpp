#include "ReaperExtTemplateIGraphics.h"
#include "ReaperExt_include_in_plug_src.h"

#include "IControls.h"
#include "roboto.hpp"

ReaperExtTemplateIGraphics::ReaperExtTemplateIGraphics(reaper_plugin_info_t* pRec)
: ReaperExtBase(pRec)
{
  // Use IMPAPI to import every REAPER API function you call. One you forget compiles
  // fine and is a null pointer at runtime.
  IMPAPI(GetNumTracks);
  IMPAPI(CountTracks);
  IMPAPI(InsertTrackAtIndex);

  mMakeGraphicsFunc = [&]() {
    return MakeGraphics(*this, PLUG_WIDTH, PLUG_HEIGHT, PLUG_FPS);
  };

  // Actions that can be run from the UI or from REAPER's action list. They are copied
  // into the lambdas below, which outlive this constructor.
  auto showMessage = []() {
    MessageBox(gParent, "Hello from ReaperExtTemplateIGraphics!", "ReaperExtTemplateIGraphics", MB_OK);
  };

  auto addTrack = []() {
    InsertTrackAtIndex(GetNumTracks(), false);
  };

  // args: name, lambda, add to Extensions menu, toggle state ptr, context menu id, menu label
  RegisterAction("ReaperExtTemplateIGraphics: Show message", showMessage, true, nullptr, nullptr, "Show message");
  RegisterAction("ReaperExtTemplateIGraphics: Add track", addTrack);
  RegisterAction("ReaperExtTemplateIGraphics: Show/Hide UI", [this]() { ShowHideMainWindow(); }, true, GetWindowTogglePtr(), nullptr, "Show/Hide UI");
  RegisterAction("ReaperExtTemplateIGraphics: Toggle dock UI", [this]() { ToggleDocking(); }, true, GetDockTogglePtr(), nullptr, "Toggle dock UI");

  mLayoutFunc = [this, addTrack](IGraphics* pGraphics) {
    const IRECT bounds = pGraphics->GetBounds();

    auto GetBounds = [](int ctrlIdx, const IRECT& b) {
      // Controls use a fixed-width column; the background fills everything
      const IRECT col = b.GetFromTLHC(PLUG_WIDTH, PLUG_WIDTH);
      switch (ctrlIdx) {
        case 0: return b; // background
        case 1: return col.GetGridCell(0, 3, 1).GetPadded(-20.f).SubRectVertical(2, 0).GetMidVPadded(20.f);
        case 2: return col.GetGridCell(0, 2, 2).GetPadded(-20.f).SubRectVertical(2, 1).GetMidVPadded(20.f);
        case 3: return col.GetGridCell(1, 3, 1);
        case 4: return col.GetGridCell(2, 3, 1).GetPadded(-20.f);
        default: return b;
      }
    };

    // The window is resizable: on later calls just reposition the existing controls
    if (pGraphics->NControls()) {
      for (int i = 0; i < pGraphics->NControls(); i++)
        pGraphics->GetControl(i)->SetTargetAndDrawRECTs(GetBounds(i, bounds));
      return;
    }

    pGraphics->SetLayoutOnResize(true);
    pGraphics->LoadFont("Roboto-Regular", (void*) ROBOTO_REGULAR, ROBOTO_REGULAR_length);
    pGraphics->AttachPanelBackground(COLOR_GRAY);

    pGraphics->AttachControl(new IVButtonControl(GetBounds(1, bounds), [addTrack](IControl* pCaller) {
      SplashClickActionFunc(pCaller);
      addTrack();
    }, "Add Track"));

    pGraphics->AttachControl(new IVButtonControl(GetBounds(2, bounds), [this](IControl* pCaller) {
      SplashClickActionFunc(pCaller);
      ToggleDocking();
    }, "Dock"));

    pGraphics->AttachControl(new ITextControl(GetBounds(3, bounds), "", IText(24, EAlign::Center)), kCtrlTagText);

    pGraphics->AttachControl(new IVSliderControl(GetBounds(4, bounds), [](IControl* pCaller) {
      WDL_String str;
      str.SetFormatted(32, "slider %f\n", pCaller->GetValue());
      ShowConsoleMsg(str.Get());
    }, "Value:", DEFAULT_STYLE, true, EDirection::Horizontal));

    UpdateTrackCount(true);
  };
}

void ReaperExtTemplateIGraphics::OnIdle()
{
  UpdateTrackCount(false);
}

void ReaperExtTemplateIGraphics::UpdateTrackCount(bool force)
{
  const int tracks = CountTracks(0);

  if (!force && tracks == mPrevTrackCount)
    return;

  mPrevTrackCount = tracks;

  if (IGraphics* pGraphics = GetUI())
  {
    if (IControl* pText = pGraphics->GetControlWithTag(kCtrlTagText))
      pText->As<ITextControl>()->SetStrFmt(64, "NumTracks: %i", tracks);
  }
}
