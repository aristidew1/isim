# Bundled fonts

isim renders text with these fonts on every Linux distribution, the way iOS always has its system font, so layout
and pixels do not depend on the host's fonts. Adwaita Sans (derived from Inter) and Adwaita Mono (derived from Iosevka)
from the GNOME project, version 51, under the SIL Open Font License 1.1 (`LICENSE-OFL.txt`). `build.py` installs
them to `out/share/fonts`; the runtime registers that directory at startup. Host fonts remain the fallback for other
scripts and emoji.

The files here are the upstream ones. The installed copies are modified versions under the same licence (the fonts
have no Reserved Font Name): `buildlib/fontmetrics.py` gives them the line metrics of San Francisco, the iOS system
font they stand in for (ascender 1950, descender -494, no line gap, in 2048ths of an em), so a line of text is as tall
as on iOS (17 pt: 20.287 pt). The glyphs are unchanged.
