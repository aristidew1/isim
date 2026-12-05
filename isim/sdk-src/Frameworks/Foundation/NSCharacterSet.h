#pragma once
#import <Foundation/NSObject.h>
NS_ASSUME_NONNULL_BEGIN
@class NSString, NSData;
typedef uint32_t UTF32Char;   /* a Unicode scalar */
enum { NSOpenStepUnicodeReservedBase = 0xF400 };
/* isim: predicate-backed sets over every Unicode scalar; the standard sets follow the Unicode General Category
   (Apple's documented definitions, Unicode 15.1 like iOS 18) */
@interface NSCharacterSet : NSObject <NSCopying, NSMutableCopying>
@property (class, readonly, copy) NSCharacterSet *controlCharacterSet;
@property (class, readonly, copy) NSCharacterSet *whitespaceCharacterSet;
@property (class, readonly, copy) NSCharacterSet *whitespaceAndNewlineCharacterSet;
@property (class, readonly, copy) NSCharacterSet *decimalDigitCharacterSet;
@property (class, readonly, copy) NSCharacterSet *letterCharacterSet;
@property (class, readonly, copy) NSCharacterSet *lowercaseLetterCharacterSet;
@property (class, readonly, copy) NSCharacterSet *uppercaseLetterCharacterSet;
@property (class, readonly, copy) NSCharacterSet *nonBaseCharacterSet;
@property (class, readonly, copy) NSCharacterSet *alphanumericCharacterSet;
@property (class, readonly, copy) NSCharacterSet *decomposableCharacterSet;
@property (class, readonly, copy) NSCharacterSet *illegalCharacterSet;
@property (class, readonly, copy) NSCharacterSet *punctuationCharacterSet;
@property (class, readonly, copy) NSCharacterSet *capitalizedLetterCharacterSet;
@property (class, readonly, copy) NSCharacterSet *symbolCharacterSet;
@property (class, readonly, copy) NSCharacterSet *newlineCharacterSet;
+ (NSCharacterSet *)characterSetWithRange:(NSRange)aRange;
+ (NSCharacterSet *)characterSetWithCharactersInString:(NSString *)aString;
+ (NSCharacterSet *)characterSetWithBitmapRepresentation:(NSData *)data;
+ (nullable NSCharacterSet *)characterSetWithContentsOfFile:(NSString *)fName;
- (BOOL)characterIsMember:(unichar)aCharacter;
@property (readonly, copy) NSData *bitmapRepresentation;
@property (readonly, copy) NSCharacterSet *invertedSet;
- (BOOL)longCharacterIsMember:(UTF32Char)theLongChar;
- (BOOL)isSupersetOfSet:(NSCharacterSet *)theOtherSet;
- (BOOL)hasMemberInPlane:(uint8_t)thePlane;
@end
@interface NSMutableCharacterSet : NSCharacterSet <NSCopying, NSMutableCopying>
- (void)addCharactersInRange:(NSRange)aRange;
- (void)removeCharactersInRange:(NSRange)aRange;
- (void)addCharactersInString:(NSString *)aString;
- (void)removeCharactersInString:(NSString *)aString;
- (void)formUnionWithCharacterSet:(NSCharacterSet *)otherSet;
- (void)formIntersectionWithCharacterSet:(NSCharacterSet *)otherSet;
- (void)invert;
/* the factories again, returning mutable sets (Swift: class func control() ... and init(range:), as in Apple's SDK) */
+ (NSMutableCharacterSet *)controlCharacterSet NS_SWIFT_NAME(control());
+ (NSMutableCharacterSet *)whitespaceCharacterSet NS_SWIFT_NAME(whitespace());
+ (NSMutableCharacterSet *)whitespaceAndNewlineCharacterSet NS_SWIFT_NAME(whitespaceAndNewline());
+ (NSMutableCharacterSet *)decimalDigitCharacterSet NS_SWIFT_NAME(decimalDigit());
+ (NSMutableCharacterSet *)letterCharacterSet NS_SWIFT_NAME(letter());
+ (NSMutableCharacterSet *)lowercaseLetterCharacterSet NS_SWIFT_NAME(lowercaseLetter());
+ (NSMutableCharacterSet *)uppercaseLetterCharacterSet NS_SWIFT_NAME(uppercaseLetter());
+ (NSMutableCharacterSet *)nonBaseCharacterSet NS_SWIFT_NAME(nonBase());
+ (NSMutableCharacterSet *)alphanumericCharacterSet NS_SWIFT_NAME(alphanumeric());
+ (NSMutableCharacterSet *)decomposableCharacterSet NS_SWIFT_NAME(decomposable());
+ (NSMutableCharacterSet *)illegalCharacterSet NS_SWIFT_NAME(illegal());
+ (NSMutableCharacterSet *)punctuationCharacterSet NS_SWIFT_NAME(punctuation());
+ (NSMutableCharacterSet *)capitalizedLetterCharacterSet NS_SWIFT_NAME(capitalizedLetter());
+ (NSMutableCharacterSet *)symbolCharacterSet NS_SWIFT_NAME(symbol());
+ (NSMutableCharacterSet *)newlineCharacterSet NS_SWIFT_NAME(newline());
+ (NSMutableCharacterSet *)characterSetWithRange:(NSRange)aRange;
+ (NSMutableCharacterSet *)characterSetWithCharactersInString:(NSString *)aString;
+ (NSMutableCharacterSet *)characterSetWithBitmapRepresentation:(NSData *)data;
+ (nullable NSMutableCharacterSet *)characterSetWithContentsOfFile:(NSString *)fName;
@end
@interface NSString (NSCharacterSetAdditions)
- (NSString *)stringByTrimmingCharactersInSet:(NSCharacterSet *)set;
- (NSRange)rangeOfCharacterFromSet:(NSCharacterSet *)set;
- (NSRange)rangeOfCharacterFromSet:(NSCharacterSet *)searchSet options:(NSStringCompareOptions)mask;
- (NSRange)rangeOfCharacterFromSet:(NSCharacterSet *)searchSet options:(NSStringCompareOptions)mask range:(NSRange)rangeOfReceiverToSearch;
- (NSArray<NSString *> *)componentsSeparatedByCharactersInSet:(NSCharacterSet *)set;
@end
#if !defined(__swift__)   /* Objective-C only: Swift has its own Foundation API for these */
@interface NSCharacterSet (NSURLUtilities)
@property (class, readonly, copy) NSCharacterSet *URLUserAllowedCharacterSet;
@property (class, readonly, copy) NSCharacterSet *URLPasswordAllowedCharacterSet;
@property (class, readonly, copy) NSCharacterSet *URLHostAllowedCharacterSet;
@property (class, readonly, copy) NSCharacterSet *URLPathAllowedCharacterSet;
@property (class, readonly, copy) NSCharacterSet *URLQueryAllowedCharacterSet;
@property (class, readonly, copy) NSCharacterSet *URLFragmentAllowedCharacterSet;
@end
#endif
NS_ASSUME_NONNULL_END
