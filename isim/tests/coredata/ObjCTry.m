#import "ObjCTry.h"

NSException *CDTCatchException(NS_NOESCAPE void (^block)(void)) {
    @try {
        block();
    } @catch (NSException *e) {
        return e;
    }
    return nil;
}

NSString *CDTExceptionName(NSException *exception) { return exception.name; }
