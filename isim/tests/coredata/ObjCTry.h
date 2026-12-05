// Swift cannot catch Objective-C exceptions; the Core Data self-test checks the ones iOS raises through this.
#import <Foundation/Foundation.h>

NS_ASSUME_NONNULL_BEGIN
/// Runs `block` and returns the NSException it raised, or nil.
NSException *_Nullable CDTCatchException(NS_NOESCAPE void (^block)(void));
/// The exception's name as a plain string (whatever Swift type NSExceptionName imports as).
NSString *_Nullable CDTExceptionName(NSException *_Nullable exception);
NS_ASSUME_NONNULL_END
