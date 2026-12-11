#define TVOS_STORAGE_TEST 1
#include "../../soh/ios/TVOSStorage.mm"
#include <cassert>

void Write(NSString* base, NSString* name, NSData* data) {
    NSString* path=[base stringByAppendingPathComponent:name];
    [NSFileManager.defaultManager createDirectoryAtPath:path.stringByDeletingLastPathComponent withIntermediateDirectories:YES attributes:nil error:nil];
    assert([data writeToFile:path options:NSDataWritingAtomic error:nil]);
}
NSData* JSON(id object) { return [NSJSONSerialization dataWithJSONObject:object options:0 error:nil]; }
void Purge(NSString* base) { [NSFileManager.defaultManager removeItemAtPath:base error:nil]; }
int main() { @autoreleasepool {
    testDomain=[@"unbound.storage.tests." stringByAppendingString:NSUUID.UUID.UUIDString];
    NSString* area=[NSTemporaryDirectory() stringByAppendingPathComponent:testDomain];
    NSString* cache=[area stringByAppendingPathComponent:@"cache"];
    testSeeds=[area stringByAppendingPathComponent:@"seed"];
    NSData* slot=JSON(@{@"version":@1,@"sections":@{@"base":@{@"modQuest":@"MissingLink",@"playTime":@12345},@"custom":@{@"opaque":@[@1,@2,@3]}}});
    NSData* global=JSON(@{@"version":@1,@"audioSetting":@2});
    NSData* settings=JSON(@{@"CVars":@{@"enabled":@"all graphics",@"gyro":@YES}});
    for (NSString* name in @[@"Save/file1.sav",@"Save/file4.sav",@"Save/file25.sav",@"Save/file100.sav",@"games/nmq/Save/file12.sav"])
        Write(testSeeds,name,slot);
    Write(testSeeds,@"Save/global.sav",global); Write(testSeeds,@"shipofharkinian.json",settings);
    TVOSStorage_Prepare(cache.UTF8String);
    assert(Paths(cache).count==7);
    assert([[NSData dataWithContentsOfFile:[cache stringByAppendingPathComponent:@"Save/file100.sav"]] isEqual:slot]);
    Purge(cache); TVOSStorage_Prepare(cache.UTF8String); assert(Paths(cache).count==7);
    // Existing content always wins over recovery, even if timestamps disagree.
    NSData* newer=JSON(@{@"version":@1,@"sections":@{@"progress":@999}});
    Write(cache,@"Save/file4.sav",newer); TVOSStorage_Prepare(cache.UTF8String);
    assert([[NSData dataWithContentsOfFile:[cache stringByAppendingPathComponent:@"Save/file4.sav"]] isEqual:newer]);
    // Failed/partial save never replaces last known good bytes.
    NSString* path=[cache stringByAppendingPathComponent:@"Save/file25.sav"];
    Write(cache,@"Save/file25.sav",[@"partial" dataUsingEncoding:NSUTF8StringEncoding]); TVOSStorage_Changed(path.UTF8String);
    Purge(cache); TVOSStorage_Prepare(cache.UTF8String);
    assert([[NSData dataWithContentsOfFile:path] isEqual:slot]);
    // Explicit deletion survives cache eviction and suppresses seed/cloud resurrection.
    Purge(path); TVOSStorage_Deleted(path.UTF8String); assert(TVOSStorage_IsDeleted(path.UTF8String));
    Purge(cache); TVOSStorage_Prepare(cache.UTF8String); assert(![NSFileManager.defaultManager fileExistsAtPath:path]);
    Write(cache,@"Save/file25.sav",newer); TVOSStorage_Changed(path.UTF8String); assert(!TVOSStorage_IsDeleted(path.UTF8String));
    // Symlinked directories cannot read or restore outside the app-data root.
    NSString* outside=[area stringByAppendingPathComponent:@"outside"];
    Write(outside,@"file333.sav",slot);
    assert([NSFileManager.defaultManager createSymbolicLinkAtPath:[cache stringByAppendingPathComponent:@"evil"] withDestinationPath:outside error:nil]);
    assert(!Safe(cache,@"evil/Save/file333.sav"));
    assert(!Allowed(@"Save/../file1.sav")); assert(!Allowed(@"/Save/file1.sav"));
    assert(!SaveSync::IsSaveName("file0.sav")); assert(!SaveSync::IsSaveName("file01.sav"));
    assert(!SaveSync::IsSaveName("file-1.sav")); assert(!SaveSync::IsSaveName("file4.sav/other"));
    // Preferences budget includes other app keys. Overflow keeps the previous snapshot.
    NSData* before=[Defaults() dataForKey:key];
    NSMutableData* noise=[NSMutableData dataWithLength:400*1024]; arc4random_buf(noise.mutableBytes,noise.length);
    Write(cache,@"shipofharkinian.json",JSON(@{@"noise":[noise base64EncodedStringWithOptions:0]}));
    TVOSStorage_Changed([cache stringByAppendingPathComponent:@"shipofharkinian.json"].UTF8String);
    assert([[Defaults() dataForKey:key] isEqual:before]); assert(strstr(TVOSStorage_Status(),"full"));
    [Defaults() setObject:noise forKey:@"OtherAppMetadata"];
    assert(!Commit(Read())); assert([[Defaults() dataForKey:key] isEqual:before]);
    [Defaults() removeObjectForKey:@"OtherAppMetadata"];
    // Damaged recovery never replays obsolete installation saves after initialization.
    [Defaults() setObject:[@"broken" dataUsingEncoding:NSUTF8StringEncoding] forKey:key];
    Purge(cache); TVOSStorage_Prepare(cache.UTF8String); assert(Paths(cache).count==0);
    [Defaults() removePersistentDomainForName:testDomain]; Purge(area);
    puts("PASS: all slots, quest metadata, global/settings, cache eviction, seeds, deletions, corruption, symlinks and preferences limits");
} }
