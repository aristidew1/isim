/* isim runtime: app containers in the device data, laid out like Apple's Simulator lays out a device's data folder
 * (CoreSimulator's <device>/data):
 *   Containers/Bundle/Application/<UUID>/<App>.app   an installed app (isim install, isim run)
 *   Containers/Data/Application/<UUID>/              an app's data container (NSHomeDirectory: Documents, Library, tmp)
 *   Containers/Data/PluginKitPlugin/<UUID>/          an app extension's data container
 * A container's UUID stays the same for a bundle identifier on a device: a name-based UUID (RFC 4122 version 5, SHA-1)
 * of the device's UDID, the container class and the bundle identifier, so every part of isim (the runtime, the
 * frameworks, SpringBoard, the isim command) finds an app's container without a registry. (simctl keeps a random UUID
 * per install instead.) Each container holds .com.apple.mobile_container_manager.metadata.plist naming the bundle
 * identifier it belongs to (MCMMetadataIdentifier), as on Apple's Simulator.
 * App processes start with Apple's container environment: CFFIXED_USER_HOME (the data container) and TMPDIR (its tmp).
 * Device data of isim 0.36 and older kept an app's data in Containers/<bundle id>: it moves to the app's data container
 * the first time that container is looked up. */
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#include "runtime.h"
#include "host_crypto.h"

void isim_device_udid(char *out, size_t cap);    /* host.c: <device data>/Library/isim/UDID */

/* the device data: ISIM_DATA, else ~/.local/share/isim */
static void data_dir(char *out, size_t cap) {
    const char *d = getenv("ISIM_DATA"), *h = getenv("HOME");
    if (d && *d) snprintf(out, cap, "%s", d);
    else snprintf(out, cap, "%s/.local/share/isim", h && *h ? h : "/tmp");
}

/* the namespace of container UUIDs: uuid5(NAMESPACE_URL, "https://github.com/kolabs-dev/isim/docs/SYSTEM-PROMPTS.md#app-containers") */
static const unsigned char CONTAINER_NS[16] = { 0x6a, 0x6e, 0x4b, 0xda, 0x81, 0xcd, 0x53, 0x53,
                                                0xb5, 0x92, 0x6a, 0xde, 0x1f, 0xe2, 0x0a, 0xd2 };
static void uuid5(const char *name, char out[37]) {
    size_t n = strlen(name);
    unsigned char *buf = malloc(16 + n), h[20];
    if (!buf) { snprintf(out, 37, "00000000-0000-0000-0000-000000000000"); return; }
    memcpy(buf, CONTAINER_NS, 16);
    memcpy(buf + 16, name, n);
    isim_sha1(buf, 16 + n, h);
    free(buf);
    h[6] = (h[6] & 0x0f) | 0x50;                   /* version 5 */
    h[8] = (h[8] & 0x3f) | 0x80;                   /* RFC 4122 variant */
    snprintf(out, 37, "%02X%02X%02X%02X-%02X%02X-%02X%02X-%02X%02X-%02X%02X%02X%02X%02X%02X", h[0], h[1], h[2], h[3],
             h[4], h[5], h[6], h[7], h[8], h[9], h[10], h[11], h[12], h[13], h[14], h[15]);
}

static int valid_class(const char *cls) {
    return cls && (!strcmp(cls, "Bundle/Application") || !strcmp(cls, "Data/Application") || !strcmp(cls, "Data/PluginKitPlugin"));
}
static int valid_bundle_id(const char *id) {
    if (!id || !*id || strlen(id) > 255 || !strcmp(id, ".") || !strcmp(id, "..")) return 0;
    for (const char *p = id; *p; p++) if (*p == '/') return 0;
    return 1;
}
static void mkdirs(const char *path) {
    char b[1100]; snprintf(b, sizeof b, "%s", path);
    for (char *p = b + 1; *p; p++) if (*p == '/') { *p = 0; mkdir(b, 0755); *p = '/'; }
    mkdir(b, 0755);
}

/* The container of class cls ("Bundle/Application", "Data/Application", "Data/PluginKitPlugin") for an app or
 * extension in this process's device data: writes its path to out and returns its length, or -1 (an invalid class or
 * bundle identifier). The folder is not made here, except that an isim 0.36 data container moves to its new place. */
ISIM_GUEST_ABI int isim_container_path(const char *cls, const char *bundle_id, char *out, int cap) {
    if (!valid_class(cls) || !valid_bundle_id(bundle_id) || !out || cap <= 0) return -1;
    char data[1024], udid[64], name[400], uuid[37];
    data_dir(data, sizeof data);
    isim_device_udid(udid, sizeof udid);
    snprintf(name, sizeof name, "%s/%s/%s", udid, cls, bundle_id);
    uuid5(name, uuid);
    int n = snprintf(out, (size_t)cap, "%s/Containers/%s/%s", data, cls, uuid);
    if (n < 0 || n >= cap) return -1;
    if (strncmp(cls, "Data/", 5) == 0 && strcmp(bundle_id, "Bundle") && strcmp(bundle_id, "Data") && strcmp(bundle_id, "Shared")) {
        char old[1400]; struct stat st;
        snprintf(old, sizeof old, "%s/Containers/%s", data, bundle_id);
        if (lstat(old, &st) == 0 && S_ISDIR(st.st_mode) && access(out, F_OK) != 0) {
            char parent[1400]; snprintf(parent, sizeof parent, "%s/Containers/%s", data, cls);
            mkdirs(parent);
            if (rename(old, out) == 0) fprintf(stderr, "isim: moved %s's data to %s (Apple's container layout)\n", bundle_id, out);
        }
    }
    return n;
}

/* Makes the container folder and its metadata (MCMMetadataIdentifier: the bundle identifier); 0 or -1. */
int isim_container_make(const char *path, const char *bundle_id) {
    mkdirs(path);
    struct stat st;
    if (stat(path, &st) != 0 || !S_ISDIR(st.st_mode)) return -1;
    char meta[1200];
    snprintf(meta, sizeof meta, "%s/.com.apple.mobile_container_manager.metadata.plist", path);
    if (access(meta, F_OK) == 0) return 0;
    const char *uuid = strrchr(path, '/') ? strrchr(path, '/') + 1 : path;
    char tmp[1300]; snprintf(tmp, sizeof tmp, "%s.%d", meta, (int)getpid());
    FILE *f = fopen(tmp, "w");
    if (!f) return 0;                               /* (the container itself is there) */
    fputs("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<!DOCTYPE plist PUBLIC \"-//Apple//DTD PLIST 1.0//EN\" "
          "\"http://www.apple.com/DTDs/PropertyList-1.0.dtd\">\n<plist version=\"1.0\">\n<dict>\n"
          "\t<key>MCMMetadataIdentifier</key>\n\t<string>", f);
    for (const char *p = bundle_id; *p; p++) {
        if (*p == '&') fputs("&amp;", f); else if (*p == '<') fputs("&lt;", f); else if (*p == '>') fputs("&gt;", f); else fputc(*p, f);
    }
    fprintf(f, "</string>\n\t<key>MCMMetadataUUID</key>\n\t<string>%s</string>\n</dict>\n</plist>\n", uuid);
    fclose(f);
    rename(tmp, meta);
    return 0;
}

/* CFBundleIdentifier of a bundle's Info.plist (XML, as isim build writes it); 0 when there is none */
static int bundle_identifier(const char *bundle, char *out, size_t cap) {
    char p[1200]; snprintf(p, sizeof p, "%s/Info.plist", bundle);
    FILE *f = fopen(p, "rb");
    if (!f) return 0;
    char buf[65536]; size_t n = fread(buf, 1, sizeof buf - 1, f); fclose(f);
    buf[n] = 0;
    const char *k = strstr(buf, "<key>CFBundleIdentifier</key>");
    if (!k) return 0;
    k += strlen("<key>CFBundleIdentifier</key>");
    k += strspn(k, " \t\r\n");
    if (strncmp(k, "<string>", 8)) return 0;
    k += 8;
    const char *e = strstr(k, "</string>");
    if (!e) return 0;
    size_t o = 0;
    while (k < e && o + 1 < cap) {
        if (!strncmp(k, "&amp;", 5)) { out[o++] = '&'; k += 5; }
        else if (!strncmp(k, "&lt;", 4)) { out[o++] = '<'; k += 4; }
        else if (!strncmp(k, "&gt;", 4)) { out[o++] = '>'; k += 4; }
        else out[o++] = *k++;
    }
    out[o] = 0;
    return o > 0;
}

/* An app process's container environment, set before the app's code runs, as Apple's Simulator starts apps:
 * CFFIXED_USER_HOME, the data container (NSHomeDirectory), and TMPDIR, its tmp folder. Only with device data
 * (ISIM_DATA, or an app the shell starts); ISIM_HOME, isim's manual override, stands for the data container. */
void isim_app_container_env(const char *exe) {
    char path[1100];
    const char *home = getenv("ISIM_HOME"), *data = getenv("ISIM_DATA");
    if (home && *home) snprintf(path, sizeof path, "%s", home);
    else {
        if (!getenv("ISIM_CLIENT_SOCK") && !(data && *data)) return;
        char bundle[1100], id[300];
        snprintf(bundle, sizeof bundle, "%s", exe);
        char *slash = strrchr(bundle, '/');
        if (!slash) return;
        *slash = 0;
        size_t bl = strlen(bundle);
        int appex = bl > 6 && !strcmp(bundle + bl - 6, ".appex");
        if (!appex && !(bl > 4 && !strcmp(bundle + bl - 4, ".app"))) return;
        if (!bundle_identifier(bundle, id, sizeof id)) return;
        if (isim_container_path(appex ? "Data/PluginKitPlugin" : "Data/Application", id, path, sizeof path) < 0) return;
        if (isim_container_make(path, id)) return;
    }
    char tmp[1200];
    snprintf(tmp, sizeof tmp, "%s/tmp", path);
    mkdirs(tmp);
    setenv("CFFIXED_USER_HOME", path, 1);
    setenv("TMPDIR", tmp, 1);
}

/* isim-runtime --container CLASS BUNDLE_ID [--create]: prints the container's path (isim install, isim uninstall) */
int isim_container_command(int argc, char **argv) {
    if (argc < 2) { fprintf(stderr, "usage: isim-runtime --container Bundle/Application|Data/Application|Data/PluginKitPlugin BUNDLE_ID [--create]\n"); return 2; }
    char path[1100];
    if (isim_container_path(argv[0], argv[1], path, sizeof path) < 0) {
        fprintf(stderr, "isim: no container for %s %s (classes: Bundle/Application, Data/Application, Data/PluginKitPlugin)\n", argv[0], argv[1]);
        return 2;
    }
    if (argc > 2 && !strcmp(argv[2], "--create") && isim_container_make(path, argv[1])) {
        fprintf(stderr, "isim: cannot make %s: %s\n", path, strerror(errno));
        return 1;
    }
    printf("%s\n", path);
    return 0;
}
