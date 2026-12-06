/* NSCharacterSet / NSMutableCharacterSet (predicate-backed, over every Unicode scalar U+0000...U+10FFFF) and the
 * NSString methods that use them. The standard sets are Apple's documented definitions on the Unicode General Category
 * (isim_unicode_category.h, generated from Unicode 15.1 like iOS 18's ICU). */
#import <Foundation/Foundation.h>
#import <objc/runtime.h>
#include "isim_unicode_category.h"

typedef BOOL (^isim_cs_test)(UTF32Char c);

/* the General Category of a scalar: the last run that starts at or before it */
static enum isim_ucat ucat(UTF32Char c) {
    if (c > 0x10FFFF) return ISIM_UCAT_Cn;
    size_t lo = 0, hi = sizeof isim_ucat_runs / sizeof *isim_ucat_runs;
    while (hi - lo > 1) { size_t mid = (lo + hi) / 2; if ((isim_ucat_runs[mid] >> 5) <= c) lo = mid; else hi = mid; }
    return (enum isim_ucat)(isim_ucat_runs[lo] & 31);
}
/* canonically decomposable: an odd number of run starts at or before it */
static BOOL decomposable(UTF32Char c) {
    size_t lo = 0, hi = sizeof isim_decomposable_runs / sizeof *isim_decomposable_runs;   /* first start > c */
    while (lo < hi) { size_t mid = (lo + hi) / 2; if (isim_decomposable_runs[mid] <= c) lo = mid + 1; else hi = mid; }
    return lo & 1;
}
#define CAT(x) (1u << ISIM_UCAT_##x)
enum {
    CAT_L = CAT(Lu) | CAT(Ll) | CAT(Lt) | CAT(Lm) | CAT(Lo), CAT_M = CAT(Mn) | CAT(Mc) | CAT(Me), CAT_N = CAT(Nd) | CAT(Nl) | CAT(No),
    CAT_P = CAT(Pc) | CAT(Pd) | CAT(Ps) | CAT(Pe) | CAT(Pi) | CAT(Pf) | CAT(Po), CAT_S = CAT(Sm) | CAT(Sc) | CAT(Sk) | CAT(So),
};
static isim_cs_test in_categories(uint32_t mask) { return ^BOOL(UTF32Char c) { return (mask >> ucat(c)) & 1; }; }
static BOOL is_newline(UTF32Char c) { return (c >= 0x0A && c <= 0x0D) || c == 0x85 || c == 0x2028 || c == 0x2029; }
static BOOL is_whitespace(UTF32Char c) { return c == 0x09 || ucat(c) == ISIM_UCAT_Zs; }

/* the scalar at a UTF-16 index (a surrogate pair counts as one, *len 2) */
static UTF32Char scalar_at(NSString *s, NSUInteger i, NSUInteger end, NSUInteger *len) {
    unichar c = [s characterAtIndex:i];
    *len = 1;
    if (c >= 0xD800 && c < 0xDC00 && i + 1 < end) {
        unichar d = [s characterAtIndex:i + 1];
        if (d >= 0xDC00 && d < 0xE000) { *len = 2; return 0x10000 + ((UTF32Char)(c - 0xD800) << 10) + (d - 0xDC00); }
    }
    return c;
}
/* the scalar that ends at a UTF-16 index (exclusive) */
static UTF32Char scalar_before(NSString *s, NSUInteger i, NSUInteger start, NSUInteger *len) {
    unichar c = [s characterAtIndex:i - 1];
    *len = 1;
    if (c >= 0xDC00 && c < 0xE000 && i - 1 > start) {
        unichar h = [s characterAtIndex:i - 2];
        if (h >= 0xD800 && h < 0xDC00) { *len = 2; return 0x10000 + ((UTF32Char)(h - 0xD800) << 10) + (c - 0xDC00); }
    }
    return c;
}

static int cmp_scalar(const void *a, const void *b) {
    UTF32Char x = *(const UTF32Char *)a, y = *(const UTF32Char *)b;
    return x < y ? -1 : x > y;
}

@interface NSCharacterSet ()
@property (nonatomic, copy) isim_cs_test test;
@end
/* a set's membership test: its predicate, or its own -longCharacterIsMember: when a subclass answers membership (a
   bridged Swift CharacterSet, an app's subclass) */
static isim_cs_test test_of(NSCharacterSet *s);

@implementation NSCharacterSet
+ (instancetype)_with:(isim_cs_test)t { NSCharacterSet *s = [self new]; s.test = t; return s; }
/* the standard sets: one shared immutable instance each (NSCharacterSet itself); a fresh set for NSMutableCharacterSet */
#define STANDARD(name, block)                                                                                         \
    + (instancetype)name {                                                                                            \
        static NSCharacterSet *shared;                                                                                \
        if (self != [NSCharacterSet class]) return [self _with:block];                                               \
        static dispatch_once_t once;                                                                                  \
        dispatch_once(&once, ^{ shared = [NSCharacterSet _with:block]; });                                            \
        return shared;                                                                                                \
    }
STANDARD(controlCharacterSet, in_categories(CAT(Cc) | CAT(Cf)))                          /* Cc, Cf */
STANDARD(whitespaceCharacterSet, ^BOOL(UTF32Char c) { return is_whitespace(c); })       /* Zs, U+0009 */
STANDARD(whitespaceAndNewlineCharacterSet, ^BOOL(UTF32Char c) { return is_whitespace(c) || is_newline(c); })  /* Z*, U+0009...U+000D, U+0085 */
STANDARD(newlineCharacterSet, ^BOOL(UTF32Char c) { return is_newline(c); })             /* U+000A...U+000D, U+0085, U+2028, U+2029 */
STANDARD(decimalDigitCharacterSet, in_categories(CAT(Nd)))                               /* Nd */
STANDARD(letterCharacterSet, in_categories(CAT_L | CAT_M))                               /* L*, M* */
STANDARD(lowercaseLetterCharacterSet, in_categories(CAT(Ll)))                            /* Ll */
STANDARD(uppercaseLetterCharacterSet, in_categories(CAT(Lu) | CAT(Lt)))                  /* Lu, Lt */
STANDARD(nonBaseCharacterSet, in_categories(CAT_M))                                      /* M* */
STANDARD(alphanumericCharacterSet, in_categories(CAT_L | CAT_M | CAT_N))                 /* L*, M*, N* */
STANDARD(decomposableCharacterSet, ^BOOL(UTF32Char c) { return decomposable(c); })      /* canonical decompositions */
STANDARD(illegalCharacterSet, in_categories(CAT(Cn)))                                    /* unassigned code points */
STANDARD(punctuationCharacterSet, in_categories(CAT_P))                                  /* P* */
STANDARD(capitalizedLetterCharacterSet, in_categories(CAT(Lt)))                          /* Lt */
STANDARD(symbolCharacterSet, in_categories(CAT_S))                                       /* S* */
+ (instancetype)characterSetWithRange:(NSRange)r {
    return [self _with:^BOOL(UTF32Char c) { return c >= r.location && c - r.location < r.length; }];
}
/* the string's scalars, sorted, searched by bisection */
+ (instancetype)characterSetWithCharactersInString:(NSString *)str {
    NSUInteger n = str.length, k = 0;
    NSMutableData *d = [NSMutableData dataWithLength:n * sizeof(UTF32Char)];
    UTF32Char *u = d.mutableBytes;
    for (NSUInteger i = 0, len; i < n; i += len) u[k++] = scalar_at(str, i, n, &len);
    qsort(u, k, sizeof *u, cmp_scalar);
    return [self _with:^BOOL(UTF32Char c) {
        const UTF32Char *v = d.bytes;
        size_t lo = 0, hi = k;
        while (lo < hi) { size_t mid = (lo + hi) / 2; if (v[mid] < c) lo = mid + 1; else hi = mid; }
        return lo < k && v[lo] == c;
    }];
}
/* Apple's bitmap format: 8192 bytes for the Basic Multilingual Plane (bit c & 7 of byte c >> 3), then, for each other
   plane with members, its number (1...16) and its 8192 bytes */
+ (instancetype)characterSetWithBitmapRepresentation:(NSData *)data {
    NSUInteger n = data.length;
    NSMutableData *planes[17] = { nil };
    const uint8_t *b = data.bytes;
    planes[0] = [NSMutableData dataWithLength:8192];
    memcpy(planes[0].mutableBytes, b, n < 8192 ? n : 8192);
    for (NSUInteger o = 8192; o + 1 <= n; o += 8193) {
        uint8_t p = b[o];
        if (p < 1 || p > 16) break;
        planes[p] = [NSMutableData dataWithLength:8192];
        memcpy(planes[p].mutableBytes, b + o + 1, n - o - 1 < 8192 ? n - o - 1 : 8192);
    }
    NSArray *keep = [NSArray arrayWithObjects:planes count:1];   /* the BMP is always present */
    NSMutableDictionary *other = [NSMutableDictionary dictionary];
    for (int p = 1; p <= 16; p++) if (planes[p]) other[@(p)] = planes[p];
    NSDictionary *more = [other copy];
    return [self _with:^BOOL(UTF32Char c) {
        if (c > 0x10FFFF) return NO;
        NSData *plane = c < 0x10000 ? keep[0] : more[@(c >> 16)];
        if (!plane) return NO;
        UTF32Char lo = c & 0xFFFF;
        return (((const uint8_t *)plane.bytes)[lo >> 3] >> (lo & 7)) & 1;
    }];
}
+ (instancetype)characterSetWithContentsOfFile:(NSString *)path {
    NSData *d = [NSData dataWithContentsOfFile:path];
    return d ? [self characterSetWithBitmapRepresentation:d] : nil;
}
- (NSData *)bitmapRepresentation {
    NSMutableData *out = [NSMutableData dataWithLength:8192];
    uint8_t *bmp = out.mutableBytes;
    for (UTF32Char c = 0; c < 0x10000; c++) if ([self longCharacterIsMember:c]) bmp[c >> 3] |= 1 << (c & 7);
    for (uint8_t p = 1; p <= 16; p++) {
        if (![self hasMemberInPlane:p]) continue;
        uint8_t plane[8193] = { p };
        for (UTF32Char lo = 0; lo < 0x10000; lo++) if ([self longCharacterIsMember:(UTF32Char)p << 16 | lo]) plane[1 + (lo >> 3)] |= 1 << (lo & 7);
        [out appendBytes:plane length:sizeof plane];
    }
    return out;
}
- (NSCharacterSet *)invertedSet { isim_cs_test t = test_of(self); return [NSCharacterSet _with:^BOOL(UTF32Char c) { return !t(c); }]; }
- (BOOL)characterIsMember:(unichar)c { return [self longCharacterIsMember:c]; }
- (BOOL)longCharacterIsMember:(UTF32Char)c {
    isim_cs_test t = self.test;
    if (t) return t(c);
    /* a subclass that answers only -characterIsMember: (the Basic Multilingual Plane) */
    if (c <= 0xFFFF && class_getMethodImplementation(object_getClass(self), @selector(characterIsMember:)) !=
                           class_getMethodImplementation([NSCharacterSet class], @selector(characterIsMember:)))
        return [self characterIsMember:(unichar)c];
    return NO;
}
- (BOOL)hasMemberInPlane:(uint8_t)plane {
    if (plane > 16) return NO;
    isim_cs_test t = test_of(self);
    for (UTF32Char lo = 0; lo < 0x10000; lo++) if (t((UTF32Char)plane << 16 | lo)) return YES;
    return NO;
}
- (BOOL)isSupersetOfSet:(NSCharacterSet *)o {
    isim_cs_test t = test_of(self), u = test_of(o);
    for (UTF32Char c = 0; c <= 0x10FFFF; c++) if (u(c) && !t(c)) return NO;
    return YES;
}
- (id)copyWithZone:(NSZone *)z { return self; }
- (id)mutableCopyWithZone:(NSZone *)z { NSMutableCharacterSet *m = [NSMutableCharacterSet new]; m.test = test_of(self); return m; }
@end

static isim_cs_test test_of(NSCharacterSet *s) {
    static isim_cs_test none;
    static dispatch_once_t once;
    dispatch_once(&once, ^{ none = ^BOOL(UTF32Char c) { return NO; }; });
    if (!s) return none;
    Class base = [NSCharacterSet class], cls = object_getClass(s);
    if (class_getMethodImplementation(cls, @selector(longCharacterIsMember:)) == class_getMethodImplementation(base, @selector(longCharacterIsMember:)) &&
        class_getMethodImplementation(cls, @selector(characterIsMember:)) == class_getMethodImplementation(base, @selector(characterIsMember:)))
        return s.test ?: none;
    return ^BOOL(UTF32Char c) { return [s longCharacterIsMember:c]; };
}

@implementation NSMutableCharacterSet
#define MUTABLE(name) + (NSMutableCharacterSet *)name { return (NSMutableCharacterSet *)[super name]; }
MUTABLE(controlCharacterSet) MUTABLE(whitespaceCharacterSet) MUTABLE(whitespaceAndNewlineCharacterSet) MUTABLE(newlineCharacterSet)
MUTABLE(decimalDigitCharacterSet) MUTABLE(letterCharacterSet) MUTABLE(lowercaseLetterCharacterSet) MUTABLE(uppercaseLetterCharacterSet)
MUTABLE(nonBaseCharacterSet) MUTABLE(alphanumericCharacterSet) MUTABLE(decomposableCharacterSet) MUTABLE(illegalCharacterSet)
MUTABLE(punctuationCharacterSet) MUTABLE(capitalizedLetterCharacterSet) MUTABLE(symbolCharacterSet)
+ (NSMutableCharacterSet *)characterSetWithRange:(NSRange)r { return (NSMutableCharacterSet *)[super characterSetWithRange:r]; }
+ (NSMutableCharacterSet *)characterSetWithCharactersInString:(NSString *)s { return (NSMutableCharacterSet *)[super characterSetWithCharactersInString:s]; }
+ (NSMutableCharacterSet *)characterSetWithBitmapRepresentation:(NSData *)d { return (NSMutableCharacterSet *)[super characterSetWithBitmapRepresentation:d]; }
+ (NSMutableCharacterSet *)characterSetWithContentsOfFile:(NSString *)p { return (NSMutableCharacterSet *)[super characterSetWithContentsOfFile:p]; }
- (void)addCharactersInRange:(NSRange)r { [self formUnionWithCharacterSet:[NSCharacterSet characterSetWithRange:r]]; }
- (void)removeCharactersInRange:(NSRange)r { [self _remove:[NSCharacterSet characterSetWithRange:r]]; }
- (void)addCharactersInString:(NSString *)s { [self formUnionWithCharacterSet:[NSCharacterSet characterSetWithCharactersInString:s]]; }
- (void)removeCharactersInString:(NSString *)s { [self _remove:[NSCharacterSet characterSetWithCharactersInString:s]]; }
- (void)_remove:(NSCharacterSet *)o {
    isim_cs_test t = test_of(self), u = test_of(o);
    self.test = ^BOOL(UTF32Char c) { return t(c) && !u(c); };
}
- (void)formUnionWithCharacterSet:(NSCharacterSet *)o {
    isim_cs_test t = test_of(self), u = test_of(o);
    self.test = ^BOOL(UTF32Char c) { return t(c) || u(c); };
}
- (void)formIntersectionWithCharacterSet:(NSCharacterSet *)o {
    isim_cs_test t = test_of(self), u = test_of(o);
    self.test = ^BOOL(UTF32Char c) { return t(c) && u(c); };
}
- (void)invert { isim_cs_test t = test_of(self); self.test = ^BOOL(UTF32Char c) { return !t(c); }; }
- (id)copyWithZone:(NSZone *)z { return [NSCharacterSet _with:test_of(self)]; }
@end

/* Searches go by scalar: a supplementary character (a surrogate pair) matches as one, with a range of length 2. */
@implementation NSString (NSCharacterSetAdditions)
- (NSString *)stringByTrimmingCharactersInSet:(NSCharacterSet *)set {
    NSUInteger n = self.length, a = 0, b = n, len;
    while (a < n && [set longCharacterIsMember:scalar_at(self, a, n, &len)]) a += len;
    while (b > a && [set longCharacterIsMember:scalar_before(self, b, a, &len)]) b -= len;
    return [self substringWithRange:NSMakeRange(a, b - a)];
}
- (NSRange)rangeOfCharacterFromSet:(NSCharacterSet *)set { return [self rangeOfCharacterFromSet:set options:0 range:NSMakeRange(0, self.length)]; }
- (NSRange)rangeOfCharacterFromSet:(NSCharacterSet *)set options:(NSStringCompareOptions)mask {
    return [self rangeOfCharacterFromSet:set options:mask range:NSMakeRange(0, self.length)];
}
- (NSRange)rangeOfCharacterFromSet:(NSCharacterSet *)set options:(NSStringCompareOptions)mask range:(NSRange)r {
    BOOL anchored = (mask & NSAnchoredSearch) != 0;
    NSUInteger len, end = NSMaxRange(r);
    if (mask & NSBackwardsSearch) {
        for (NSUInteger i = end; i > r.location; i -= len) {
            if ([set longCharacterIsMember:scalar_before(self, i, r.location, &len)]) return NSMakeRange(i - len, len);
            if (anchored) break;
        }
    } else for (NSUInteger i = r.location; i < end; i += len) {
        if ([set longCharacterIsMember:scalar_at(self, i, end, &len)]) return NSMakeRange(i, len);
        if (anchored) break;
    }
    return NSMakeRange(NSNotFound, 0);
}
- (NSArray<NSString *> *)componentsSeparatedByCharactersInSet:(NSCharacterSet *)set {
    NSMutableArray *out = [NSMutableArray array];
    NSUInteger start = 0, n = self.length, len = 1;
    for (NSUInteger i = 0; i <= n; i += len) {
        if (i == n) { [out addObject:[self substringWithRange:NSMakeRange(start, i - start)]]; break; }
        if ([set longCharacterIsMember:scalar_at(self, i, n, &len)]) { [out addObject:[self substringWithRange:NSMakeRange(start, i - start)]]; start = i + len; }
    }
    return out;
}
@end
