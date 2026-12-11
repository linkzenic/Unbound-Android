#import "TVOSStorage.h"
#import <Foundation/Foundation.h>
#ifndef TVOS_STORAGE_TEST
#import <UIKit/UIKit.h>
#endif
#include "SaveSyncPolicy.h"
#include <zlib.h>
#include <arpa/inet.h>
#include <cstring>

// Preferences survive tvOS cache eviction. Keep a bounded, compressed snapshot;
// immutable game/mod archives belong in the personally signed app bundle.
namespace {
NSString* root;
NSString* const key = @"Unbound.SaveRecovery.v1";
NSObject* lock = [NSObject new];
const char* status = "Local save recovery is ready.";
#ifdef TVOS_STORAGE_TEST
NSString* testDomain; NSString* testSeeds;
#endif
NSUserDefaults* Defaults() {
#ifdef TVOS_STORAGE_TEST
    return [[NSUserDefaults alloc] initWithSuiteName:testDomain];
#else
    return NSUserDefaults.standardUserDefaults;
#endif
}
NSString* Domain() {
#ifdef TVOS_STORAGE_TEST
    return testDomain;
#else
    return NSBundle.mainBundle.bundleIdentifier;
#endif
}
NSString* Seeds() {
#ifdef TVOS_STORAGE_TEST
    return testSeeds;
#else
    return [NSBundle.mainBundle.resourcePath stringByAppendingPathComponent:@"InitialData"];
#endif
}
bool Allowed(NSString* name) {
    if ([name isEqual:@"shipofharkinian.json"]) return true;
    // Discover every slot, including game-specific save directories, without
    // depending on the current file-select UI's slot count or quest type.
    return [name.pathComponents containsObject:@"Save"] &&
           SaveSync::IsSaveName(name.lastPathComponent.UTF8String) &&
           ![name.pathComponents containsObject:@".."] && !name.isAbsolutePath;
}
bool Safe(NSString* base, NSString* name) {
    if (!Allowed(name)) return false;
    NSString* current=base;
    for (NSString* component in name.pathComponents) {
        current=[current stringByAppendingPathComponent:component];
        NSDictionary* a=[NSFileManager.defaultManager attributesOfItemAtPath:current error:nil];
        if ([a[NSFileType] isEqual:NSFileTypeSymbolicLink]) return false;
    }
    return true;
}
bool Valid(NSString* name, NSData* data) {
    if (!data.length || data.length>8*1024*1024) return false;
    id json=[NSJSONSerialization JSONObjectWithData:data options:0 error:nil];
    if (![json isKindOfClass:NSDictionary.class]) return false;
    if ([name isEqual:@"shipofharkinian.json"]) return true;
    if (![json[@"version"] isKindOfClass:NSNumber.class]) return false;
    if ([name.lastPathComponent isEqual:@"global.sav"]) return true;
    return [json[@"sections"] isKindOfClass:NSDictionary.class];
}
NSMutableDictionary* Read() {
    NSData* packed=[Defaults() dataForKey:key];
    if (packed.length<4) return [NSMutableDictionary dictionary];
    uint32_t size; [packed getBytes:&size length:4]; size=ntohl(size);
    if (!size || size>16*1024*1024) return [NSMutableDictionary dictionary];
    NSMutableData* raw=[NSMutableData dataWithLength:size]; uLongf count=size;
    if (uncompress((Bytef*)raw.mutableBytes,&count,(const Bytef*)packed.bytes+4,packed.length-4)!=Z_OK || count!=size)
        return [NSMutableDictionary dictionary];
    id value=[NSPropertyListSerialization propertyListWithData:raw options:NSPropertyListMutableContainers format:nil error:nil];
    NSMutableDictionary* clean=[NSMutableDictionary dictionary];
    if (![value isKindOfClass:NSDictionary.class]) return clean;
    for (id name in value) {
        if (![name isKindOfClass:NSString.class] || !Allowed(name)) continue;
        id entry=value[name]; if (![entry isKindOfClass:NSDictionary.class]) continue;
        if ([entry[@"deleted"] isKindOfClass:NSNumber.class] && [entry[@"deleted"] boolValue]) clean[name]=@{@"deleted":@YES};
        else if ([entry[@"data"] isKindOfClass:NSData.class] && Valid(name,entry[@"data"]) && [entry[@"date"] isKindOfClass:NSDate.class]) clean[name]=entry;
    }
    return clean;
}
bool Commit(NSDictionary* files) {
    NSData* raw=[NSPropertyListSerialization dataWithPropertyList:files format:NSPropertyListBinaryFormat_v1_0 options:0 error:nil];
    if (!raw || raw.length>16*1024*1024) { status="Local recovery is full. Export saves or use iCloud sync."; return false; }
    uLongf size=compressBound(raw.length); NSMutableData* packed=[NSMutableData dataWithLength:size+4];
    uint32_t length=htonl((uint32_t)raw.length); memcpy(packed.mutableBytes,&length,4);
    if (compress2((Bytef*)packed.mutableBytes+4,&size,(const Bytef*)raw.bytes,raw.length,Z_BEST_COMPRESSION)!=Z_OK) return false;
    packed.length=size+4;
    NSMutableDictionary* domain=[[Defaults() persistentDomainForName:Domain()] mutableCopy] ?: [NSMutableDictionary dictionary];
    domain[key]=packed;
    NSData* estimate=[NSPropertyListSerialization dataWithPropertyList:domain format:NSPropertyListXMLFormat_v1_0 options:0 error:nil];
    if (packed.length>256*1024 || !estimate || estimate.length>480*1024) {
        status="Local recovery is full; the previous backup was retained. Export saves or use iCloud sync.";
        NSLog(@"[TVStorage] %s",status); return false;
    }
    [Defaults() setObject:packed forKey:key]; [Defaults() synchronize];
    status="Local saves and settings are protected against cache cleanup.";
    return true;
}
NSSet* Paths(NSString* base) {
    NSMutableSet* paths=[NSMutableSet set];
    NSDirectoryEnumerator* e=[NSFileManager.defaultManager enumeratorAtPath:base];
    for (NSString* name in e) {
        if ([e.fileAttributes[NSFileType] isEqual:NSFileTypeSymbolicLink]) { [e skipDescendants]; continue; }
        if (Allowed(name) && Safe(base,name)) [paths addObject:name];
    }
    return paths;
}
void Capture(NSMutableDictionary* files, NSString* name) {
    if (!Safe(root,name)) return;
    NSString* path=[root stringByAppendingPathComponent:name];
    NSData* data=[NSData dataWithContentsOfFile:path];
    if (!Valid(name,data)) return;
    files[name]=@{@"data":data,@"date":[NSFileManager.defaultManager attributesOfItemAtPath:path error:nil][NSFileModificationDate] ?: NSDate.date};
}
void Snapshot() {
    @synchronized(lock) {
        if (!root) return;
        NSMutableDictionary* files=Read();
        for (NSString* name in Paths(root)) Capture(files,name);
        Commit(files);
    }
}
NSString* Relative(const char* path) {
    if (!root || !path) return nil;
    NSString* full=[[NSString stringWithUTF8String:path] stringByStandardizingPath];
    NSString* prefix=[root stringByAppendingString:@"/"];
    if (![full hasPrefix:prefix]) return nil;
    NSString* name=[full substringFromIndex:prefix.length];
    return Safe(root,name) ? name : nil;
}
}
extern "C" void TVOSStorage_Prepare(const char* path) {
    @synchronized(lock) {
        root=[[NSString stringWithUTF8String:path] stringByStandardizingPath];
        NSMutableDictionary* files=Read();
        // Independent marker survives a corrupt recovery record. Never replay an
        // installation seed after an intentional deletion or a later play session.
        BOOL first=![Defaults() boolForKey:@"Unbound.RecoveryInitialized.v1"];
        NSMutableSet* paths=[Paths(root) mutableCopy];
        for (NSString* name in files) if (Allowed(name)) [paths addObject:name];
        if (first) [paths unionSet:Paths(Seeds())];
        for (NSString* name in paths) {
            if (!Safe(root,name)) continue;
            NSString* destination=[root stringByAppendingPathComponent:name];
            if ([NSFileManager.defaultManager fileExistsAtPath:destination]) continue;
            NSDictionary* entry=files[name];
            if ([entry[@"deleted"] boolValue]) continue;
            NSData* data=entry[@"data"]; NSDate* date=entry[@"date"];
            if (!Valid(name,data) && first && Safe(Seeds(),name)) {
                NSString* seed=[Seeds() stringByAppendingPathComponent:name];
                data=[NSData dataWithContentsOfFile:seed];
                date=[NSFileManager.defaultManager attributesOfItemAtPath:seed error:nil][NSFileModificationDate];
            }
            if (!Valid(name,data)) continue;
            [NSFileManager.defaultManager createDirectoryAtPath:destination.stringByDeletingLastPathComponent withIntermediateDirectories:YES attributes:nil error:nil];
            if ([data writeToFile:destination options:NSDataWritingAtomic error:nil] && date)
                [NSFileManager.defaultManager setAttributes:@{NSFileModificationDate:date} ofItemAtPath:destination error:nil];
        }
        for (NSString* name in Paths(root)) Capture(files,name);
        if (Commit(files)) { [Defaults() setBool:YES forKey:@"Unbound.RecoveryInitialized.v1"]; [Defaults() synchronize]; }
    }
#ifndef TVOS_STORAGE_TEST
    dispatch_async(dispatch_get_main_queue(),^{
        static id observer; static NSTimer* timer;
        if (!observer) observer=[NSNotificationCenter.defaultCenter addObserverForName:UIApplicationWillResignActiveNotification object:nil queue:nil usingBlock:^(NSNotification*){Snapshot();}];
        if (!timer) timer=[NSTimer scheduledTimerWithTimeInterval:30 repeats:YES block:^(NSTimer*){Snapshot();}];
    });
#endif
}
extern "C" void TVOSStorage_Changed(const char* path) {
    @synchronized(lock) {
        NSString* name=Relative(path); if (!name) return;
        NSMutableDictionary* files=Read(); Capture(files,name); Commit(files);
    }
}
extern "C" void TVOSStorage_Deleted(const char* path) {
    @synchronized(lock) {
        NSString* name=Relative(path); if (!name || [NSFileManager.defaultManager fileExistsAtPath:[root stringByAppendingPathComponent:name]]) return;
        NSMutableDictionary* files=Read(); files[name]=@{@"deleted":@YES}; Commit(files);
    }
}
extern "C" int TVOSStorage_IsDeleted(const char* path) {
    @synchronized(lock) { NSString* name=Relative(path); return name && [Read()[name][@"deleted"] boolValue]; }
}
extern "C" const char* TVOSStorage_Status(void) { @synchronized(lock) { return status; } }
