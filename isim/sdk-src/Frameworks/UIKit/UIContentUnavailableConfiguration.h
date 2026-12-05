#pragma once
/* isim: UIContentUnavailableConfiguration (iOS 17), UIContentUnavailableView and the view controller's
   contentUnavailableConfiguration. Swift: the configuration (with its ImageProperties, TextProperties and
   ButtonProperties) and the state are structs of the UIKit overlay, as on iOS; these classes are their Objective-C side
   (__UIContentUnavailableConfiguration ... in Swift, bridged with swift_bridge like UIListContentConfiguration). */
#import <UIKit/UIView.h>
#import <UIKit/UIViewController.h>
#import <UIKit/UITableView.h>
#import <UIKit/UIConfigurationState.h>
NS_ASSUME_NONNULL_BEGIN
@class UIImage, UIColor, UIFont, UIButtonConfiguration, UIAction, UIMenu, UIBackgroundConfiguration;

NS_SWIFT_NAME(__UIContentUnavailableImageProperties)
@interface UIContentUnavailableImageProperties : NSObject <NSCopying>
@property (nullable, nonatomic, strong) UIColor *tintColor;
@property (nonatomic) CGFloat cornerRadius;
@property (nonatomic) CGSize maximumSize;
@end
NS_SWIFT_NAME(__UIContentUnavailableTextProperties)
@interface UIContentUnavailableTextProperties : NSObject <NSCopying>
@property (nonatomic, strong) UIFont *font;
@property (nonatomic, strong) UIColor *color;
@property (nonatomic) NSTextAlignment alignment;
@property (nonatomic) NSInteger numberOfLines;
@end
NS_SWIFT_NAME(__UIContentUnavailableButtonProperties)
@interface UIContentUnavailableButtonProperties : NSObject <NSCopying>
@property (nullable, nonatomic, copy) UIAction *primaryAction;
@property (nullable, nonatomic, copy) UIMenu *menu;
@property (nonatomic, getter=isEnabled) BOOL enabled;
@end

NS_SWIFT_NAME(__UIContentUnavailableConfiguration) __attribute__((swift_bridge("UIContentUnavailableConfiguration")))
@interface UIContentUnavailableConfiguration : NSObject <UIContentConfiguration>
+ (instancetype)emptyConfiguration NS_SWIFT_NAME(empty());
+ (instancetype)loadingConfiguration NS_SWIFT_NAME(loading());
+ (instancetype)searchConfiguration NS_SWIFT_NAME(search());
@property (nullable, nonatomic, strong) UIImage *image;
@property (nonatomic, readonly) UIContentUnavailableImageProperties *imageProperties;
@property (nullable, nonatomic, copy) NSString *text;
@property (nonatomic, readonly) UIContentUnavailableTextProperties *textProperties;
@property (nullable, nonatomic, copy) NSString *secondaryText;
@property (nonatomic, readonly) UIContentUnavailableTextProperties *secondaryTextProperties;
@property (nullable, nonatomic, copy) UIButtonConfiguration *button NS_REFINED_FOR_SWIFT;
@property (nonatomic, readonly) UIContentUnavailableButtonProperties *buttonProperties;
@property (nullable, nonatomic, copy) UIButtonConfiguration *secondaryButton NS_REFINED_FOR_SWIFT;
@property (nonatomic, readonly) UIContentUnavailableButtonProperties *secondaryButtonProperties;
@property (nonatomic) NSDirectionalEdgeInsets directionalLayoutMargins;
@property (nonatomic) CGFloat imageToTextPadding, textToSecondaryTextPadding, textToButtonPadding, buttonToSecondaryButtonPadding;
@property (nullable, nonatomic, strong) UIColor *backgroundColor;      /* isim: stands in for `background` */
- (UIView *)makeContentView;
/* isim: the Swift value's setters of the property groups (they take a copy) */
- (void)_isim_setImageProperties:(UIContentUnavailableImageProperties *)properties;
- (void)_isim_setTextProperties:(UIContentUnavailableTextProperties *)properties;
- (void)_isim_setSecondaryTextProperties:(UIContentUnavailableTextProperties *)properties;
- (void)_isim_setButtonProperties:(UIContentUnavailableButtonProperties *)properties;
- (void)_isim_setSecondaryButtonProperties:(UIContentUnavailableButtonProperties *)properties;
@end

NS_SWIFT_UI_ACTOR
@interface UIContentUnavailableView : UIView
- (instancetype)initWithConfiguration:(UIContentUnavailableConfiguration *)configuration;
@property (nonatomic, copy) UIContentUnavailableConfiguration *configuration;
@end

NS_SWIFT_NAME(__UIContentUnavailableConfigurationState) __attribute__((swift_bridge("UIContentUnavailableConfigurationState")))
@interface UIContentUnavailableConfigurationState : NSObject
#if !defined(__swift__)
<UIConfigurationState>
#endif
- (instancetype)initWithTraitCollection:(UITraitCollection *)traitCollection NS_DESIGNATED_INITIALIZER;
- (nullable instancetype)initWithCoder:(NSCoder *)coder NS_DESIGNATED_INITIALIZER;
@property (nonatomic, strong) UITraitCollection *traitCollection;
@property (nullable, nonatomic, copy) NSString *searchText;
/* isim: the custom states by key, for the Swift struct's bridging */
@property (nonatomic, copy, setter=_isim_setCustom:) NSDictionary<NSString *, id> *_isim_custom;
@end

@interface UIViewController (UIContentUnavailable)
@property (nullable, nonatomic, copy) id<UIContentConfiguration> contentUnavailableConfiguration;
@property (nonatomic, readonly) UIContentUnavailableConfigurationState *contentUnavailableConfigurationState;
- (void)setNeedsUpdateContentUnavailableConfiguration;
- (void)updateContentUnavailableConfigurationUsingState:(UIContentUnavailableConfigurationState *)state;
@end
NS_ASSUME_NONNULL_END
