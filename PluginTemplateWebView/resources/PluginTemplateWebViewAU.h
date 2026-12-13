
#include <TargetConditionals.h>
#if TARGET_OS_IOS == 1 || TARGET_OS_VISION == 1
#import <UIKit/UIKit.h>
#else
#import <Cocoa/Cocoa.h>
#endif

#define IPLUG_AUVIEWCONTROLLER IPlugAUViewController_vPluginTemplateWebView
#define IPLUG_AUAUDIOUNIT IPlugAUAudioUnit_vPluginTemplateWebView
#import <PluginTemplateWebViewAU/IPlugAUViewController.h>
#import <PluginTemplateWebViewAU/IPlugAUAudioUnit.h>

//! Project version number for PluginTemplateWebViewAU.
FOUNDATION_EXPORT double PluginTemplateWebViewAUVersionNumber;

//! Project version string for PluginTemplateWebViewAU.
FOUNDATION_EXPORT const unsigned char PluginTemplateWebViewAUVersionString[];

@class IPlugAUViewController_vPluginTemplateWebView;
