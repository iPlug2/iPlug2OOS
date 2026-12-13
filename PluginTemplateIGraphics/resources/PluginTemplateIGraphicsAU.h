
#include <TargetConditionals.h>
#if TARGET_OS_IOS == 1 || TARGET_OS_VISION == 1
#import <UIKit/UIKit.h>
#else
#import <Cocoa/Cocoa.h>
#endif

#define IPLUG_AUVIEWCONTROLLER IPlugAUViewController_vPluginTemplateIGraphics
#define IPLUG_AUAUDIOUNIT IPlugAUAudioUnit_vPluginTemplateIGraphics
#import <PluginTemplateIGraphicsAU/IPlugAUViewController.h>
#import <PluginTemplateIGraphicsAU/IPlugAUAudioUnit.h>

//! Project version number for PluginTemplateIGraphicsAU.
FOUNDATION_EXPORT double PluginTemplateIGraphicsAUVersionNumber;

//! Project version string for PluginTemplateIGraphicsAU.
FOUNDATION_EXPORT const unsigned char PluginTemplateIGraphicsAUVersionString[];

@class IPlugAUViewController_vPluginTemplateIGraphics;
