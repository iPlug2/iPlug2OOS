
#include <TargetConditionals.h>
#if TARGET_OS_IOS == 1 || TARGET_OS_VISION == 1
#import <UIKit/UIKit.h>
#else
#import <Cocoa/Cocoa.h>
#endif

#define IPLUG_AUVIEWCONTROLLER IPlugAUViewController_vPluginTemplate
#define IPLUG_AUAUDIOUNIT IPlugAUAudioUnit_vPluginTemplate
#import <PluginTemplateAU/IPlugAUViewController.h>
#import <PluginTemplateAU/IPlugAUAudioUnit.h>

//! Project version number for PluginTemplateAU.
FOUNDATION_EXPORT double PluginTemplateAUVersionNumber;

//! Project version string for PluginTemplateAU.
FOUNDATION_EXPORT const unsigned char PluginTemplateAUVersionString[];

@class IPlugAUViewController_vPluginTemplate;
