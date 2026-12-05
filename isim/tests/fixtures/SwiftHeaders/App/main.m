// An Objective-C app that imports a Swift static library's generated header, as XcodeGen's "Copy Swift Objective-C
// Interface Header" phase installs it: $(BUILT_PRODUCTS_DIR)/include/SwiftLib/SwiftLib-Swift.h.
#import <UIKit/UIKit.h>
#import <SwiftLib/SwiftLib-Swift.h>

@interface AppDelegate : UIResponder <UIApplicationDelegate>
@end
@implementation AppDelegate
- (BOOL)application:(UIApplication *)application didFinishLaunchingWithOptions:(NSDictionary *)options {
    NSLog(@"SwiftHeaders: %@", [SLGreeter greeting:@"Objective-C"]);
    return YES;
}
@end

int main(int argc, char *argv[]) {
    @autoreleasepool {
        return UIApplicationMain(argc, argv, nil, NSStringFromClass(AppDelegate.class));
    }
}
