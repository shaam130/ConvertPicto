#!/usr/bin/env python3
"""
PixelShrink site generator.

    python3 build.py        -> regenerates everything in dist/

Edit the SITE / ADS / ANALYTICS blocks below, then rebuild. Every page in
dist/ is a fully self-contained HTML file (CSS + JS inlined) so nothing can
fail to load, wherever you open or host it. Deploy the dist/ folder.
"""
import json, html, shutil, datetime, sys, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))
import blog as blogmod
import covers as covermod

ROOT = Path(__file__).parent
SRC, DIST = ROOT / "src", ROOT / "dist"

# =====================================================================
# 1. CONFIG — the only block most people need to touch
# =====================================================================
SITE = {
    "name": "ConvertPicto",
    "domain": "https://convertpicto.com",     # your real domain, no trailing slash
    "tagline": "Free image tools that run entirely in your browser",
    "contact_email": "contact@ihtishamkhalil.com",
    "year": datetime.date.today().year,

    # Logo text is split into a normal part + a gradient part, e.g. ("Pixel", "Shrink").
    # Rename the site by changing "name" above AND this pair.
    "logo": ("Convert", "Picto"),

    # Logo image (optional). Path relative to this file — SVG or PNG. Leave "" to use the
    # generated letter-mark instead. It's inlined into every page (no extra request) and
    # also becomes the favicon and the icon on the social-share image.
    "logo_file": "src/logo.svg",
    "logo_show_text": True,     # False if your logo file is a full wordmark with the name in it

    # "Designed & developed by …" credit in the footer (a followed link to your own site).
    # Set both to "" to remove the credit line.
    "designer": {"name": "Ihtisham Khalil", "url": "https://ihtishamkhalil.com/"},

    # Author page (/author/<slug>) and the byline/author box on every article.
    "author": {
        "name": "Ihtisham Khalil", "slug": "ihtisham-khalil", "role": "Web developer and creator of ConvertPicto",
        "website": "https://ihtishamkhalil.com/",
        "github": "https://github.com/shaam130",
        "linkedin": "https://www.linkedin.com/in/ihtisham-khalil-387481212/",
        "devto": "https://dev.to/ihtisham130",
        "short_bio": "Independent web developer who designs, builds and maintains ConvertPicto, and tests every claim in these guides on the real tools.",
    },

    # Contact page + footer. Leave any value "" to hide it.
    "contact": {
        "phone": "",                 # e.g. "+92 300 1234567"
        "whatsapp": "",              # e.g. "923001234567" (digits only, with country code)
        "location": "",              # e.g. "Karachi, Pakistan"
        "hours": "",                 # e.g. "Replies within 1–2 business days"
    },
    "repo": "https://github.com/shaam130/ConvertPicto",   # "" to hide the source links
    "social": {                      # full URLs; leave "" to hide
        "x": "", "facebook": "", "instagram": "",
        "linkedin": "https://www.linkedin.com/in/ihtisham-khalil-387481212/",
        "github": "https://github.com/shaam130/ConvertPicto", "youtube": "",
    },
}

ADS = {
    # Set enabled=True and paste your AdSense publisher ID + slot IDs once approved.
    # Until then, dashed placeholders show you exactly where the ads will render.
    "enabled": False,
    # While enabled=False: show dashed placeholder boxes where ads will go?  False = nothing
    # rendered at all (recommended while you wait for AdSense approval).
    "placeholders": False,
    # APPLICATION PHASE: set client to your real "ca-pub-..." ID and verify=True. That puts the
    # AdSense site-verification script in every page <head> and generates /ads.txt, but still
    # renders NO ad units (enabled stays False). Flip enabled=True only after approval.
    "verify": True,
    "client": "ca-pub-XXXXXXXXXXXXXXXX",
    "slots": {"top": "1111111111", "mid": "2222222222", "side": "3333333333", "bottom": "4444444444"},
}

ANALYTICS = {"ga4": ""}   # e.g. "G-XXXXXXXXXX" — leave empty to disable

# Clean URLs: links become /png-to-jpg instead of png-to-jpg.html. Turn ON for real hosting
# (Hostinger/cPanel via the generated .htaccess; Netlify/Vercel handle it natively).
# Leave OFF only while previewing dist/ by double-clicking files on your computer.
CLEAN_URLS = True

# =====================================================================
# 2. FORMAT KNOWLEDGE — used to write unique copy for every page
# =====================================================================
F = {
    "png":  dict(label="PNG",  full="Portable Network Graphics", out=True,  lossy=False, alpha=True,
                 blurb="lossless and supports transparency — ideal for logos, icons, screenshots and anything you'll keep editing",
                 weakness="PNG files are lossless but often large, especially photos or detailed screenshots"),
    "jpg":  dict(label="JPG",  full="JPEG", out=True, lossy=True, alpha=False,
                 blurb="the most universally supported photo format — small files that open in every app, email client and printer",
                 weakness="JPG can't hold transparency, and every re-save loses a little quality"),
    "webp": dict(label="WebP", full="WebP", out=True, lossy=True, alpha=True,
                 blurb="25–35% smaller than JPG or PNG at the same visual quality, with transparency — the go-to for fast websites",
                 weakness="WebP is compact and modern, but some older software, email clients and design tools still won't open it"),
    "bmp":  dict(label="BMP",  full="Windows Bitmap", out=True, lossy=False, alpha=False,
                 blurb="an uncompressed Windows bitmap — large, but still required by some legacy software, embedded systems and print workflows",
                 weakness="BMP files are uncompressed, so they're huge — a converted version is usually a fraction of the size"),
    "ico":  dict(label="ICO",  full="Windows Icon", out=True, lossy=False, alpha=True,
                 blurb="the favicon format — browsers and Windows read it natively, and one file can bundle several sizes",
                 weakness="ICO files are meant for favicons and Windows icons; converting them makes the artwork usable anywhere"),
    "gif":  dict(label="GIF",  full="Graphics Interchange Format", out=False, lossy=True, alpha=True,
                 blurb="a 256-colour format mostly used for simple animations",
                 weakness="GIF is limited to 256 colours. Only the first frame of an animated GIF is converted"),
    "avif": dict(label="AVIF", full="AV1 Image File Format", out=False, lossy=True, alpha=True,
                 blurb="the newest and most efficient image format",
                 weakness="AVIF is extremely efficient, but support outside modern browsers is still patchy"),
    "svg":  dict(label="SVG",  full="Scalable Vector Graphics", out=False, lossy=False, alpha=True,
                 blurb="a vector format that scales to any size",
                 weakness="SVG is a vector format — many apps and platforms need a normal pixel image instead"),
}

CONVERSIONS = [
    ("png", "jpg"), ("png", "webp"), ("png", "bmp"), ("png", "ico"),
    ("jpg", "png"), ("jpg", "webp"), ("jpg", "bmp"), ("jpg", "ico"),
    ("webp", "png"), ("webp", "jpg"), ("webp", "bmp"), ("webp", "ico"),
    ("gif", "png"), ("gif", "jpg"), ("gif", "webp"), ("gif", "bmp"),
    ("bmp", "png"), ("bmp", "jpg"), ("bmp", "webp"), ("bmp", "ico"),
    ("avif", "png"), ("avif", "jpg"), ("avif", "webp"),
    ("svg", "png"), ("svg", "jpg"), ("svg", "webp"), ("svg", "ico"),
    ("ico", "png"),
]
PDF_SOURCES = ["jpg", "png", "webp"]

# =====================================================================
# 3. TOOL DEFINITIONS
# =====================================================================
TOOLS = {}   # slug -> dict

def add(slug, **kw):
    kw["slug"] = slug
    TOOLS[slug] = kw
    return kw

COMMON_FAQ = [
    ("Is this tool free?", "Yes — every tool on {site} is completely free, with no account, no watermark and no file limits. The site is supported by ads."),
    ("Are my images uploaded to a server?", "No. {site} runs entirely inside your browser, using the browser's built-in Canvas API and, for lossless WebP, a small open-source WebAssembly encoder (libwebp) that is bundled with the site and also runs on your device. Your files are read locally, processed on your device and never sent anywhere — we don't even have a server that could receive them."),
    ("Does it work on my phone?", "Yes. The site is fully responsive and works in any modern mobile browser (Chrome, Safari, Firefox, Edge). Processing large images is naturally slower on a phone than on a laptop."),
]

def conv_tool(src, dst):
    S, D = F[src], F[dst]
    slug = f"{src}-to-{dst}"
    title = f"Convert {S['label']} to {D['label']}"
    lossy_note = ""
    if D["lossy"]:
        lossy_note = f" Use the quality slider to balance file size against sharpness — 80–90% is visually identical to the original for most images."
    elif S["lossy"] and not D["lossy"]:
        lossy_note = f" {D['label']} is lossless, so nothing is lost beyond what was already baked into the {S['label']}."
    alpha_note = ""
    if S["alpha"] and not D["alpha"]:
        alpha_note = f" {D['label']} has no transparency, so transparent areas are filled with a colour of your choice (white by default)."
    why = [
        (f"Why {D['label']}?", f"{D['label']} ({D['full']}) is {D['blurb']}."),
        (f"What's wrong with {S['label']}?", f"{S['weakness']}."),
    ]
    faq = [
        (f"Will I lose quality converting {S['label']} to {D['label']}?",
         (f"{D['label']} is a lossy format, so a small amount of detail is discarded. At 85%+ quality the difference is invisible to the eye, and you can always raise the slider to 100% for maximum fidelity."
          if D["lossy"] else f"No. {D['label']} is lossless — the converted image is pixel-for-pixel identical to what your browser decoded from the {S['label']} file.") + alpha_note),
        (f"Can I convert several {S['label']} files at once?", "Yes. Drop as many files as you like — each one is converted individually and you can grab them one by one or all together as a ZIP."),
    ]
    if src == "gif": faq.append(("Does it work with animated GIFs?", f"Only the first frame is converted — {D['label']} is a still-image format. If you need the animation kept, a video format (MP4/WebM) is the usual choice."))
    if src == "svg": faq.append(("What size will the output be?", "If your SVG declares a width and height, that size is used. If it only has a viewBox, it's rendered 1024 px wide at the correct aspect ratio. Use the Resize tool afterwards if you need a specific size."))
    if src == "avif": faq.append(("My AVIF file won't open — why?", "AVIF decoding is handled by your browser. Chrome 85+, Firefox 93+ and Safari 16+ all support it; if you're on something older, updating your browser fixes it."))
    if src == "avif":
        faq.append((f"Why is the {D['label']} bigger than my AVIF?", f"AVIF is a newer, more efficient format, so the same picture needs fewer bytes. In our test of five photographs, the JPG made by this tool at the default 85% quality was 1.7 to 2.2 times the size of the AVIF, and the PNG was 16 to 19 times the size, because PNG stores every pixel exactly. The bigger file is the price of a format that opens everywhere."))
        faq.append(("How do I open an AVIF file on Windows or in Photoshop?", "Support depends on your software and version. Windows may need an AV1 or AVIF extension from the Microsoft Store to preview AVIF files, and some older editors cannot open them at all. Converting the file here avoids the problem, because JPG and PNG open in everything."))
        faq.append((f"Should I convert AVIF to JPG or PNG?", "Choose JPG for photographs and anything you will upload or email, because the files are far smaller. Choose PNG when the image has transparency, sharp text or flat colours, or when you need an exact copy of what the AVIF showed. JPG cannot keep transparent areas."))
    if dst == "ico": faq.append(("Which icon sizes should I pick?", "16×16, 32×32 and 48×48 (the defaults) cover browser tabs, bookmarks and Windows shortcuts. Add 64–256 px if you also need high-DPI or app-icon use."))
    if dst == "bmp": faq.append(("Why is the BMP so much bigger?", "BMP stores every pixel uncompressed — a 1920×1080 image is always about 6 MB. That's normal; only use BMP when a specific program requires it."))
    return add(slug,
        category="convert", src=src, dst=dst,
        h1=f"{S['label']} to {D['label']} Converter", howto=f"How to convert {S['label']} to {D['label']}",
        page_title=f"{S['label']} to {D['label']} Converter — Free & Private | {SITE['name']}",
        meta=f"Convert {S['label']} to {D['label']} online for free. Fast, private, no upload — everything runs in your browser. Batch convert multiple files and download as ZIP.",
        card=f"{S['label']} → {D['label']}", card_desc=f"Convert {S['full']} to {D['label']}",
        lead=f"Drop a {S['label']} file below and get a {D['label']} back in seconds.{lossy_note} No upload, no sign-up, no watermark.",
        config={"mode": "convert", "from": src, "to": dst, "dropTitle": f"Drop your {S['label']} file here or click to upload", "dropSub": f"Also accepts any other image format — the output will be {D['label']}"},
        why=why,
        steps=[("Upload", f"drag your {S['label']} file(s) onto the box, click to browse, or paste from the clipboard."),
               ("Adjust", "pick the output format if you change your mind, and set the quality or icon sizes." if D["lossy"] or dst == "ico" else "the output format is already set — optionally pick a background colour for transparent areas." if not D["alpha"] else "the output format is already set to " + D["label"] + " — nothing else to do."),
               ("Download", f"grab each {D['label']} individually, or all of them at once as a ZIP.")],
        faq=faq,
        keywords=[f"{src} to {dst}", f"convert {src} to {dst}", f"{src} to {dst} converter online"],
    )

for s, d in CONVERSIONS:
    conv_tool(s, d)

def compress_tool(fmt):
    X = F[fmt]
    if fmt == "png":
        lead = "Shrink PNG files by 50–80% with smart palette compression — the same technique TinyPNG uses — right in your browser. Transparency is preserved."
        why = [("How PNG compression works", "A normal PNG stores 16 million possible colours per pixel. Most images only use a few hundred distinct ones, so we build an optimised palette of up to 256 colours and re-encode the image against it. Dithering smooths gradients so the result is visually identical at a fraction of the size."),
               ("When to use it", "Screenshots, UI graphics, logos, illustrations and any image with transparency. For photographs, converting to WebP or JPG usually gives even smaller files.")]
        faq = [("Will I lose quality?", "Technically a small amount — the image is reduced to at most 256 colours. For graphics and screenshots the result is indistinguishable; for photos with subtle gradients, keep dithering on and use the full 256-colour palette."),
               ("Is transparency kept?", "Yes. Fully transparent and semi-transparent pixels both survive compression."),
               ("Why is my file not much smaller?", "If the PNG was already 8-bit (indexed) or very small, there's little left to squeeze. Try lowering the palette size, or convert to WebP for a bigger win.")]
        cfg = {"mode": "compress", "format": "png", "dropTitle": "Drop PNG files here or click to upload", "dropSub": "Any image format works — the output is an optimised PNG"}
    else:
        lead = f"Shrink and reduce {X['label']} file size online. Drag the quality slider, watch the size drop, download. Everything happens in your browser — nothing is uploaded."
        why = [("Pick the right quality", "60–75% is the sweet spot for most photos — the file often shrinks by half or more with no visible difference. Go lower (30–50%) for thumbnails or background images where sharpness matters less."),
               ("Want it even smaller?", "Converting to WebP instead usually cuts another 25–35% at the same visual quality." if fmt == "jpg" else "WebP is already one of the most efficient formats — pairing compression with the Resize tool is the next lever if you need to go smaller.")]
        faq = [("Does compression reduce quality?", f"{X['label']} is a lossy format, so yes — but at 70%+ the difference is invisible for most photos. You can always re-run with a different setting; the original file on your device is never modified."),
               ("What's a good target size?", "For web images, under 200 KB is a good goal for a large hero photo and under 50 KB for thumbnails.")]
        cfg = {"mode": "compress", "format": fmt, "dropTitle": f"Drop {X['label']} files here or click to upload", "dropSub": f"Any image format works — the output is a compressed {X['label']}"}
    return add(f"compress-{fmt}", category="compress", fmt=fmt,
        h1=f"Compress {X['label']} Online", howto=f"How to compress a {X['label']}",
        page_title=f"Compress {X['label']} Online — Free, No Upload | {SITE['name']}",
        meta=f"Compress and shrink {X['label']} images online for free. Reduce {X['label']} file size in your browser with no upload and no quality surprises. Batch supported.",
        card=f"Compress {X['label']}", card_desc=f"Reduce {X['label']} file size",
        lead=lead, config=cfg, why=why,
        steps=[("Upload", f"drop your {X['label']} file(s) onto the box or click to browse."),
               ("Tune", "adjust the palette size and dithering" if fmt == "png" else "drag the quality slider — the result updates for the next file you add"),
               ("Download", "each compressed file shows its before/after size and savings.")],
        faq=faq, keywords=[f"compress {fmt}", f"{fmt} compressor", f"reduce {fmt} file size"])

for f_ in ["jpg", "png", "webp"]:
    compress_tool(f_)

# ---- "Compress to N KB" tools: the engine searches for the best quality that fits under the target ----
TARGETS = {
    20: dict(use="signatures, small profile pictures and the smallest upload limits on application and exam forms",
             tip="At 20 KB a photo has to be small. Expect roughly passport-thumbnail dimensions; if the form also asks for a minimum width and height, resize first and then compress.",
             q="Why does my image get smaller in pixels at 20 KB?",
             a="Quality alone cannot always get a large photo under 20 KB. The tool lowers quality first, down to 50%, and only then shrinks the pixel dimensions, in the smallest steps that make it fit."),
    50: dict(use="passport-size photos, ID card scans and the 50 KB limits found on many online forms",
             tip="A normal phone photo is 1 to 5 MB, so getting to 50 KB means a large reduction. Most of it comes from shrinking the pixels, which is fine for a face photo that will be viewed at a small size.",
             q="Will my photo still be clear at 50 KB?",
             a="For a head-and-shoulders photo viewed at passport size, yes. The tool keeps the quality as high as the limit allows and scales the dimensions down only as much as needed. If the form demands a minimum pixel size, check the size shown on the result before you upload."),
    100: dict(use="job-portal profile photos, KYC documents and university or visa application uploads",
              tip="100 KB leaves room for a clear face photo at a decent size. A phone photo usually has to shrink in pixels as well as quality, but the result remains sharp at screen size.",
              q="Is 100 KB enough for a document scan?",
              a="For a single page of printed text, usually yes at around 1000 to 1500 pixels wide. For small print or a dense table, try 200 KB instead so the characters stay crisp."),
    200: dict(use="document photos, product pictures, email attachments and 200 KB form limits",
              tip="200 KB is enough for good-looking photos at about 1000 to 1400 pixels wide, so this is the setting where quality stays high and only large originals need scaling.",
              q="When is 200 KB the right target?",
              a="When you need a picture that still looks good on a laptop screen, such as a product photo, a scanned certificate or a profile banner, and the site allows a small but not tiny file."),
    500: dict(use="marketplace listings, blog images and uploads with a half-megabyte limit",
              tip="Many images from a phone will drop to 500 KB with little or no visible change, since the search mostly reduces quality rather than size.",
              q="Why not just use the quality slider?",
              a="Because you would have to guess. With a size limit you want the best quality that fits, and this tool finds it by testing. A 500 KB limit is usually reached by quality alone, without shrinking the image."),
}
def target_tool(kb):
    d = TARGETS[kb]
    slug = f"compress-image-to-{kb}kb"
    return add(slug, category="compress", fmt="jpg", target_kb=kb,
        h1=f"Compress Image to {kb} KB", howto=f"How to compress an image to {kb} KB",
        why_title=f"How the {kb} KB compressor works",
        page_title=f"Compress Image to {kb}KB Online — Free, No Upload | {SITE['name']}",
        meta=f"Compress any image to {kb} KB or less, online and free. Finds the best JPG quality that fits under {kb} KB. No upload: your photo never leaves your device.",
        card=f"Compress to {kb} KB", card_desc=f"Get an image under {kb} KB",
        lead=f"Drop a photo and get a JPG of {kb} KB or less. The tool tests different qualities and keeps the highest one that fits, so you do not have to guess with a slider. Nothing is uploaded.",
        config={"mode": "compress", "format": "jpg", "targetKb": kb, "dropTitle": f"Drop an image to get it under {kb} KB", "dropSub": "PNG, JPG, WebP and other formats work; the output is a JPG"},
        why=[("Best quality that fits", f"Instead of one fixed quality, the tool tries several and keeps the highest one that stays under {kb} KB. A simple photo may stay at 90% quality; a detailed one may need less."),
             ("Shrinks pixels only if it must", "Quality is lowered first, down to 50%. If the image is still too large it is scaled down in small steps until it fits, so you do not lose more resolution than necessary."),
             (f"Typical use at {kb} KB", f"This size is commonly needed for {d['use']}."),
             ("Private by design", "The search runs in your browser. IDs, signatures and documents are never uploaded to any server.")],
        steps=[("Set the target", f"it starts at {kb} KB; change the number or pick 20, 50, 100, 200 or 500 KB."),
               ("Upload", "drop your image(s) onto the box or click to browse."),
               ("Download", "the result shows its dimensions, the quality used and the final size.")],
        faq=[(f"Will the file really be under {kb} KB?", f"Yes. The limit is {kb} x 1024 bytes, the way most upload forms count a kilobyte. If an image cannot be made that small without becoming unusable, the tool says so instead of pretending, and gives you the smallest it can do."),
             (d["q"], d["a"]),
             ("What if my image is already under the limit?", "A JPG that is already under your target is returned unchanged, so it is not degraded by being re-compressed."),
             ("What format is the output?", "Always JPG, because it gives the smallest files for photos and is accepted by almost every upload form. Transparent areas of a PNG are filled with white."),
             ("Why is there a tip about dimensions?", d["tip"])],
        keywords=[f"compress image to {kb}kb", f"reduce image size to {kb}kb", f"{kb}kb photo", f"jpg under {kb}kb"])

for kb_ in TARGETS:
    target_tool(kb_)

add("resize-image", category="edit",
    h1="Resize and Shrink Images Online", howto="How to resize an image", page_title=f"Shrink and Resize Images Online Free, No Upload | {SITE['name']}",
    meta="Shrink or resize images online for free: set exact pixels or a percentage, keep the aspect ratio, and resize in batches. Runs in your browser, no upload.",
    card="Resize Image", card_desc="Scale to exact pixels or percent",
    lead="Shrink a photo or resize it to an exact size. Set a width, a height or a percentage and get a resized copy as PNG, JPG or WebP. Leave one dimension blank and it is calculated for you. Nothing is uploaded.",
    config={"mode": "resize", "to": "png", "dropTitle": "Drop images here or click to upload", "dropSub": "Set the size below first, then drop your files"},
    why=[("Exact or proportional", "Enter just a width to keep the aspect ratio, both to fit inside a box, or untick 'Keep aspect ratio' to force exact dimensions. Leaving the height blank is the safest option — the correct height is worked out for you, so nothing is ever squashed or stretched."),
         ("Quality resampling", "Images are downscaled with high-quality interpolation, so shrinking a photo stays sharp rather than jagged. Browsers do this in a single step, which is why a 4000&nbsp;px photo reduced to 800&nbsp;px still looks clean rather than pixelated."),
         ("Resize before you compress", "File size scales with area, not width. Halving both dimensions removes 75% of the pixels, which usually saves more than any quality slider will. Resize first, then compress — doing it the other way round throws the work away."),
         ("Nothing is uploaded", "The resize happens on your own device using the Canvas API. Your images are never sent anywhere, so screenshots of private dashboards, client work and photographs of documents are all safe to drop here.")],
    steps=[("Set the size", "type a width and/or height in pixels, or click 25% / 50% / 75%."), ("Upload", "drop your image(s) — the size applies to each one."), ("Download", "pick PNG, JPG or WebP output and grab the result.")],
    faq=[("Can I enlarge an image?", "Yes, but upscaling can't invent detail — a small image made larger will look softer. It works fine for modest increases of 20–50%; beyond about 2× the softness becomes obvious."),
         ("Does it resize multiple images at once?", "Yes. The same size settings apply to every file you drop; each is resized independently, and you can download them individually or all together as a ZIP."),
         ("What size should I resize to?", "For a full-width hero image, 1920–2400&nbsp;px wide. For an image inside an article, 1200–1600&nbsp;px. For a thumbnail or card, 400–600&nbsp;px. Those figures already include a 2× allowance for high-DPI screens, so an image displayed at 600&nbsp;px on the page should be exported at around 1200&nbsp;px."),
         ("Will resizing reduce the file size?", "Almost always, and usually by a lot. A 12-megapixel phone photo of about 4&nbsp;MB typically drops to under 400&nbsp;KB when resized to 1600&nbsp;px wide, before any compression is applied at all."),
         ("Does it keep transparency?", "Yes, if you export as PNG or WebP. Exporting to JPG flattens transparent areas onto a background colour, because JPG has no alpha channel."),
         ("Can I resize by percentage instead of pixels?", "Yes — the 25%, 50% and 75% buttons scale each image relative to its own dimensions, which is useful when you're resizing a batch of images that aren't all the same size.")],
    keywords=["resize image", "image resizer", "resize png", "resize jpg"])

add("rotate-image", category="edit",
    h1="Rotate Image Online", howto="How to rotate an image", page_title=f"Rotate Image Online — 90°, 180°, 270° | {SITE['name']}",
    meta="Rotate images online for free — 90, 180 or 270 degrees, plus flip. No upload, no quality loss for PNG. Works on phone and desktop.",
    card="Rotate Image", card_desc="Turn 90°, 180° or 270°",
    lead="Fix sideways photos in one click. Rotate by 90°, 180° or 270°, optionally flip, and download in PNG, JPG or WebP.",
    config={"mode": "rotate", "to": "jpg", "rotate": 90, "dropTitle": "Drop images here or click to upload", "dropSub": "Choose the rotation first, then drop your files"},
    why=[("No quality loss (for PNG/WebP lossless use)", "Rotation by right angles doesn't resample pixels, so PNG output is lossless. JPG output re-encodes at the quality you choose."),
         ("Phones are the usual culprit", "Photos taken in portrait often carry an orientation flag that some apps ignore. Rotating and re-saving bakes the correct orientation in permanently.")],
    steps=[("Pick the angle", "90° turns clockwise, 270° counter-clockwise, 180° upside down."), ("Upload", "drop your image(s)."), ("Download", "choose the output format and save.")],
    faq=[("Can I rotate by an arbitrary angle like 15°?", "Not with this tool — it's built for the right-angle fixes that cover 99% of cases. Arbitrary angles need cropping decisions that are better made in an image editor."),
         ("Does it keep EXIF data?", "No — output files are clean re-encodes without metadata, which is usually what you want for privacy when sharing photos.")],
    keywords=["rotate image", "rotate photo online", "rotate jpg"])

add("crop-image", category="edit",
    h1="Crop Image Online (Free, No Upload)", howto="How to crop an image",
    page_title=f"Crop Image Online Free: Square, 4:3, 16:9 or Any Size | {SITE['name']}",
    meta="Crop a photo online for free. Drag the box, or pick a shape such as 1:1, 4:3, 16:9 or an ID photo size. No upload, runs in your browser. Save as JPG, PNG or WebP.",
    card="Crop Image", card_desc="Crop to any shape or ID photo size",
    lead="Drop a photo, choose a shape, and drag the box over the part you want to keep. Pick a ratio such as 1:1 or 16:9, an ID photo size, or type your own size. Nothing is uploaded.",
    config={"mode": "crop", "to": "jpg", "quality": 92, "dropTitle": "Drop a photo to crop", "dropSub": "Then drag the box to choose what to keep"},
    why=[("Pick a shape, then drag", "The dropdown locks the crop box to a shape, such as a square for a profile picture or 16:9 for a video thumbnail. You then drag the box to frame the subject and pull a corner to make it larger or smaller. Choose Free if you want any shape."),
         ("Exact sizes for ID photos", "The passport and ID presets lock the shape and also save the file at the exact pixel size for that photo, worked out at 300 DPI. A 35×45 mm photo is saved as 413×531 pixels."),
         ("Crop and shrink in one step", "Many upload forms want a photo of a set shape and under a set size. Type a limit in the Keep under box and the file is cropped and then squeezed under that many KB, so you do not need a second tool."),
         ("Nothing is uploaded", "The crop happens on your own device. Photos of people and documents never leave your browser.")],
    steps=[("Choose a shape", "open the Crop to list and pick a ratio, an ID photo size, or Custom."), ("Drop your photo", "then drag the box to move it and drag a corner to resize it. The arrow keys nudge it too."), ("Download", "pick JPG, PNG or WebP, optionally set a size limit, and save the result.")],
    faq=[("Does cropping lower the quality?", "Cropping itself removes pixels outside the box and does not blur the rest. The saved file is a fresh JPG, PNG or WebP, so JPG and WebP are re-encoded at the quality you choose (92% by default). Choose PNG to keep every pixel exactly."),
         ("Can I rotate the photo first?", "Not inside this tool. Use the <a href='rotate-image.html'>Rotate Image tool</a>, save the result, and drop that into the cropper."),
         ("What does the face guide do?", "It draws a dashed oval inside the box as a rough guide for centring a head. It is not an official template, so check the rules of the place you are applying to. Our <a href='blog/passport-photo-size-guide.html'>passport photo size guide</a> lists the official head-size rules for the US, UK and Canada."),
         ("Can I crop several photos at once?", "One photo at a time, because each needs its own box. Dropping a new photo replaces the current one.")],
    keywords=["crop image online", "crop photo", "crop image to 16:9", "crop image to square", "photo cropper"])

add("passport-photo-maker", category="edit",
    h1="Passport Size Photo Maker Online (Crop to 35×45 mm and More)", howto="How to make a passport size photo",
    page_title=f"Passport Size Photo Maker: Crop to 35x45 mm, 2x2 in & More | {SITE['name']}",
    meta="Crop your photo to passport or ID size online for free. Presets for UK, EU, USA, Canada, Pakistan, China, Japan, Australia and more, saved at 300 DPI. No upload.",
    card="Passport Photo Maker", card_desc="Crop to 35×45 mm, 2×2 in and more",
    lead="Pick your country, drop a front-facing photo, and drag the box over your face. The photo is cropped to the right shape and saved at the right pixel size for 300 DPI. Nothing is uploaded.",
    config={"mode": "crop", "to": "jpg", "quality": 92, "cropPreset": "uk", "dropTitle": "Drop your photo here", "dropSub": "Pick the country first, then drag the box over your face"},
    why=[("Country presets", "The list covers the most common sizes: 35×45 mm (UK, Schengen and most EU countries, Pakistan, Japan, Australia, South Korea), 51×51 mm or 2×2 in (USA), 50×70 mm (Canada), 33×48 mm (China) and 40×60 mm (Saudi Arabia). There are also presets for the Indian passport upload (630×810 pixels), the Vietnam e-visa (472×709) and the China visa online form (354×472). Choose Custom for any other size."),
         ("Saved at the right pixel size", "Online forms ask for pixels, printers ask for millimetres. The tool works at 300 DPI, so a 35×45 mm photo is saved as 413×531 pixels, and the US 2×2 in photo as 600×600. JPG files are also tagged as 300 DPI, so most photo apps print them at the right physical size."),
         ("Under the form's size limit", "Type a limit such as 100 in the Keep under box and the JPG is compressed to fit it. If it must be shrunk to fit, the result tells you."),
         ("Your photo stays on your device", "Passport photos are sensitive. Here the crop runs in your browser, with no upload and no account. Here is <a href='blog/are-online-image-converters-safe.html'>why that matters for online image tools</a>.")],
    steps=[("Pick the size", "choose your country, or Custom for a size that is not listed."), ("Drop your photo", "use a sharp, front-facing photo, then drag the box so your face sits in the middle. Turn on the face guide if it helps."), ("Download", "set a size limit if the form has one, then save the JPG.")],
    faq=[("Will my photo be accepted?", "This tool only crops and resizes. It does not check the background colour, lighting, head size, glasses or expression, and it does not change the background. Each country has its own rules and they change, so check the official guidance for the place you are applying to before you submit or print."),
         ("Why did you not list the UAE or Nigeria?", "The sources we checked disagreed on their sizes, and a wrong preset is worse than none. Use Custom with the size from the official application page. India is listed, under its own digital upload size of 630×810 pixels. See the <a href='/india-passport-photo'>Indian passport photo tool</a>."),
         ("What is 300 DPI?", "Dots per inch. 300 is the usual print resolution. To print a 35×45 mm photo you need 413×531 pixels, which is what the preset saves."),
         ("How do I print it at the right size?", "Print at actual size or 100%, not 'fit to page'. The JPG is tagged as 300 DPI, so most photo apps print it at the size you chose. Measure one copy with a ruler before printing more, or ask a print shop to print the file at 35×45 mm. Our <a href='blog/passport-photo-size-guide.html'>passport photo size guide</a> has sizes, head-size rules and printing tips for each country."),
         ("Does it work on my phone?", "Yes. Drag the box with your finger and pull a corner to resize it.")],
    keywords=["passport size photo maker", "passport photo online", "crop passport photo", "35x45 mm photo", "2x2 inch photo"])

add("india-passport-photo", category="edit",
    h1="Indian Passport Photo Maker: Crop to 630×810 Pixels", howto="How to make an Indian passport photo",
    page_title=f"Indian Passport Photo Maker: 630x810 Pixels, Under 250 KB | {SITE['name']}",
    meta="Crop your photo to 630x810 pixels for the Indian Passport Seva 2.0 upload, saved as a JPG under 250 KB. Free, runs in your browser, no upload, no account.",
    card="India Passport Photo", card_desc="Crop to 630×810 px, under 250 KB",
    lead="Drop a front-facing photo and drag the box over your face. The tool crops it to the 630×810 pixel size that Indian passport notices ask for and saves a JPG under 250 KB. Your photo never leaves your device.",
    config={"mode": "crop", "to": "jpg", "quality": 92, "cropPreset": "in", "cropMaxKb": 250, "dropTitle": "Drop your photo here", "dropSub": "Then drag the box so your face fills most of it"},
    why=[("The size the notices ask for", "Indian embassy and High Commission notices for Global Passport Seva 2.0 give 630×810 pixels, in colour, with a white background and the face filling 80 to 85% of the picture. The box here is locked to that shape, so what you crop is what you get."),
         ("Under the file size limit", "The Bern and Kuwait notices state a maximum of 250 KB. The Keep under box is already set to 250 and the JPG is compressed to fit. Change it if your upload page shows another limit."),
         ("A rough face guide", "Switch on the face guide to see a dashed oval where the head should sit. It is only a rough aid, not the official measurement. The notices ask for the face to fill 80 to 85% of the picture, so the head should be large in the frame, with the chin and the top of the hair close to the edges."),
         ("Private by design", "Passport photos are sensitive. The crop runs in your browser, with no upload and no account. Here is <a href='/blog/how-to-check-an-image-converter-does-not-upload'>how to check that for yourself</a>.")],
    steps=[("Drop your photo", "use a sharp, evenly lit photo taken straight on, in front of a plain white wall."), ("Drag the box", "make the face fill most of the frame, with the chin and the top of the hair near the edges."), ("Download", "save the 630×810 JPG and upload it on the Passport Seva portal.")],
    faq=[("Does this tool change my background to white?", "No. It crops and resizes only. If your wall is not white, retake the photo in front of a white wall or sheet, or ask a studio. Some missions say the photo should be unaltered by computer software, so read the notice for your own mission."),
         ("Is 630×810 pixels the same as 35×45 mm?", "The shape is the same (7:9), but the pixel size is not. 35×45 mm at 300 DPI is 413×531 pixels. The Passport Seva upload notices we read give pixels, so this tool saves exactly 630×810."),
         ("What about the 2×2 inch size I saw online?", "That comes from older embassy PDFs and from reports about printed photos. A 2×2 inch photo is square, and the current upload is not. Our <a href='/blog/indian-passport-photo-size'>Indian passport photo size guide</a> explains which numbers come from which source."),
         ("Will my photo be accepted?", "This tool does not check the background, lighting, expression, glasses or head size, and the portal makes the final decision. Check the notice from your own Indian mission or the Passport Seva portal before you submit."),
         ("Can I do this on my phone?", "Yes. Drag the box with your finger and pull a corner to resize it.")],
    keywords=["indian passport photo size", "indian passport photo 630x810", "passport seva photo", "india passport photo maker", "ICAO photo india"])

add("us-passport-photo", category="edit",
    h1="US Passport and Visa Photo Maker: 2×2 Inch, 600×600 Pixels", howto="How to make a US passport or visa photo",
    page_title=f"US Passport & Visa Photo: Crop to 2x2 in, 600x600 px, Under 240 KB | {SITE['name']}",
    meta="Crop your photo to the US 2x2 inch square, saved at 600x600 pixels and under 240 KB for visa and DV uploads. Free, runs in your browser, no upload.",
    card="US Passport / Visa Photo", card_desc="2×2 in, 600×600 px, under 240 KB",
    lead="Drop a front-facing photo and drag the square over your face. The tool crops it to the US 2×2 inch shape, saves it as a 600×600 pixel JPG, and keeps it under 240 KB. Nothing is uploaded.",
    config={"mode": "crop", "to": "jpg", "quality": 92, "cropPreset": "us", "cropMaxKb": 240, "dropTitle": "Drop your photo here", "dropSub": "Then drag the square over your face"},
    why=[("The US shape and size", "A US passport photo is 2×2 inches (51×51 mm), a square. At 300 DPI that is exactly 600×600 pixels, because 2 inches is 600 pixels. The square here is locked to that shape, so what you crop is what you get."),
         ("Under 240 KB", "The State Department asks for a JPEG of no more than 240 KB for visa applications and Diversity Visa entries. The Keep under box is set to 240 and the JPG is compressed to fit. Clear it if your upload page allows a larger file."),
         ("Head size is your job", "The State Department says the head, from chin to top of hair, must measure between 1 and 1⅜ inches (25 to 35 mm) in a 2-inch photo. That is roughly half to 70% of the height. The face guide shows a rough oval, but you still need to check the head size yourself."),
         ("Private by design", "The crop runs in your browser. Your photo is not uploaded and no account is needed. Here is <a href='/blog/how-to-check-an-image-converter-does-not-upload'>how to check that for yourself</a>.")],
    steps=[("Drop your photo", "use a sharp, evenly lit photo taken straight on, in front of a plain white or off-white wall."), ("Drag the square", "centre your face and leave space above the head. The head should fill about half to 70% of the height."), ("Download", "save the 600×600 JPG, then upload it or print it at 2×2 inches.")],
    faq=[("Is this the right size for an online passport renewal?", "The renewal page on travel.state.gov tells you to upload a digital photo and lets you reposition or crop it in the application. The page we read does not give a pixel size. Several third-party sites say 54 KB to 10 MB, but we could not confirm that on the official page. Use the instructions inside the application."),
         ("Does this tool change my background to white?", "No. It crops and resizes only, and the State Department asks for an unedited photo. Take the photo in front of a plain white or off-white wall with no shadows."),
         ("Can I print the result?", "Yes. The JPG is tagged as 300 DPI, so most photo apps and print shops print it at 2×2 inches. Print at 100% or actual size, not fit to page. The State Department says photocopies and scans are not accepted for paper applications, so use real photo paper."),
         ("Will my photo be accepted?", "This tool does not check the background, lighting, expression, glasses or head size, and the State Department makes the final decision. Our <a href='/blog/us-passport-photo-size-2x2-600x600'>US passport photo size guide</a> lists what the official pages say."),
         ("Can I use it on my phone?", "Yes. Drag the square with your finger and pull a corner to resize it.")],
    keywords=["us passport photo size", "2x2 passport photo", "600x600 passport photo", "us visa photo size", "dv lottery photo size"])

add("pakistan-passport-photo", category="edit",
    h1="Pakistan Passport Photo Maker: 35×45 mm, Under 20 KB", howto="How to make a Pakistan passport photo",
    page_title=f"Pakistan Passport Photo: Crop to 35x45 mm, Under 20 KB | {SITE['name']}",
    meta="Crop your photo to 35x45 mm for the Pakistan passport e-Services upload and keep the JPG under 20 KB. Free, runs in your browser, no upload.",
    card="Pakistan Passport Photo", card_desc="35×45 mm, under 20 KB",
    lead="Drop a front-facing photo and drag the box over your head and shoulders. The tool crops it to 35×45 mm (413×531 pixels) and compresses the JPG to fit under 20 KB, shrinking the picture slightly only if it has to. Nothing is uploaded.",
    config={"mode": "crop", "to": "jpg", "quality": 92, "cropPreset": "pk", "cropMaxKb": 20, "dropTitle": "Drop your photo here", "dropSub": "Then drag the box over your head and shoulders"},
    why=[("The size on the DGI&P page", "The DGI&P e-Services page for passport applications asks for a photo 45 mm high by 35 mm wide. The box here is locked to that shape. At 300 DPI the saved file is 413×531 pixels."),
         ("Under 20 KB", "The same page says the file should be up to 20 KB. The Keep under box is set to 20 and the JPG is compressed to fit, and the result tells you if it had to shrink. If your portal screen allows a larger file, clear the box."),
         ("Read the cut-down rule", "The DGI&P page says it does not accept photos cut down from larger pictures or edited in other software. This tool crops, so run the result through the portal's own Photograph Verification box before you submit. Our guide explains this."),
         ("Private by design", "The crop runs in your browser. Your photo is not uploaded and no account is needed. Here is <a href='/blog/how-to-check-an-image-converter-does-not-upload'>how to check that for yourself</a>.")],
    steps=[("Take the photo", "use daylight, a plain white wall, and keep the camera 1.3 to 2.5 metres away, as the NADRA guidelines suggest."), ("Drag the box", "make your head and shoulders fill it, with your face in the centre."), ("Download", "save the JPG, then test it in the portal's verification box.")],
    faq=[("Will the portal accept a cropped photo?", "We do not know. The DGI&P page says photos cut down from larger pictures are not accepted, and it does not say how it checks that. Test the file in the verification box on the e-Services page. If it is rejected, retake the photo against a white wall or use a studio."),
         ("Why is the file so small?", "The DGI&P page says up to 20 KB. A 413×531 JPG is normally bigger than that, so the tool lowers the quality until it fits. Plain backgrounds and even lighting give the best result at that size."),
         ("Does this tool make the background white?", "No. It crops and resizes only. Take the photo in front of a plain white wall, at least 50 cm away from it, so there are no shadows."),
         ("Is this also the CNIC photo size?", "We did not find a CNIC photo size in millimetres in the NADRA photograph guidelines, so we do not claim one. Follow the instructions in the NADRA application you are using."),
         ("Can I use it on my phone?", "Yes. Drag the box with your finger and pull a corner to resize it.")],
    keywords=["pakistan passport photo size", "pakistan passport photo 20kb", "35x45 mm photo pakistan", "dgip photo requirements", "nadra photo size"])

add("crop-photo-to-print-size", category="edit",
    h1="Crop a Photo to a Print Size (4×6, 5×7, 8×10, Wallet)", howto="How to crop a photo to a print size",
    page_title=f"Crop Photo to 4x6, 5x7, 8x10 or Wallet Size Online | {SITE['name']}",
    meta="Crop a photo to 4x6, 5x7, 8x10, 11x14, 2x3 or wallet size online for free. Saved at 300 DPI at the exact pixel size. See the crop first. No upload.",
    card="Crop to Print Size", card_desc="4×6, 5×7, 8×10, wallet at 300 DPI",
    lead="Choose the print size, drop your photo and drag the box over the part you want to keep. The photo is saved at the exact pixel size for 300 DPI, so the shop does not crop it for you. Nothing is uploaded.",
    config={"mode": "crop", "to": "jpg", "quality": 92, "cropPreset": "p4x6", "dropTitle": "Drop your photo here", "dropSub": "Pick the print size first, then drag the box"},
    why=[("You decide what is cropped", "A phone photo is 4:3 and a 4×6 print is 3:2, so a shop will cut off part of the picture on its own. Here you see the box and place it yourself, so heads and hands are not cut off by accident."),
         ("The exact pixel size", "Each size is saved at 300 DPI: 1200×1800 for 4×6, 1500×2100 for 5×7, 2400×3000 for 8×10, 3300×4200 for 11×14, and 750×1050 for a 2.5×3.5 inch wallet photo. The JPG is also tagged as 300 DPI."),
         ("Portrait or landscape", "Tick the landscape box to turn the print sideways. The box changes shape and the pixel size flips to match."),
         ("Your photo stays on your device", "The crop runs in your browser. There is no upload and no account, so family photos stay private.")],
    steps=[("Pick the size", "choose the print size the shop or frame needs, and tick landscape if your photo is wide."), ("Drag the box", "move and resize it over the part of the photo you want to keep."), ("Download", "save the JPG and order or print it at 100%, not fit to page.")],
    faq=[("What size is a wallet photo?", "It depends on the shop. 2×3 inches and 2.5×3.5 inches are the most common, and some shops sell 2¼×3¼ or a 1.75×2.5 inch mini wallet. The preset here is 2.5×3.5. For another size use Custom. Our <a href='/blog/photo-print-sizes-inches-cm-pixels'>photo print sizes guide</a> lists what each shop reports."),
         ("How many pixels do I need for a 4×6 print?", "1200×1800 pixels for a sharp print at 300 DPI. That is only 2.2 megapixels, so almost every modern phone photo is enough."),
         ("Why does the box look different from my photo's shape?", "Because the print has a different shape. A 4:3 phone photo is cropped about 11% to become a 4×6, and a 3:2 camera photo loses about 17% to become an 8×10. The guide has the full table."),
         ("What if the shop needs a different size?", "Choose Custom, pick inches or pixels, and type the size from the shop's order page."),
         ("Should I print at actual size?", "Yes. Choose 100% or actual size, not fit to page, so the shop or printer does not resize and re-crop the image.")],
    keywords=["crop photo to 4x6", "crop photo to 5x7", "crop image to 8x10", "wallet size photo", "photo print size cropper"])

add("flip-image", category="edit",
    h1="Flip Image Online", howto="How to flip an image", page_title=f"Flip Image Online — Mirror Horizontally | {SITE['name']}",
    meta="Flip or mirror an image horizontally or vertically online for free. No upload — runs in your browser. Download as PNG, JPG or WebP.",
    card="Flip / Mirror Image", card_desc="Mirror horizontally or vertically",
    lead="Mirror an image left-to-right or top-to-bottom. Handy for selfies that came out backwards, print transfers, and symmetrical design work.",
    config={"mode": "flip", "to": "png", "flipH": True, "dropTitle": "Drop images here or click to upload", "dropSub": "Choose the flip direction first, then drop your files"},
    why=[("Horizontal vs vertical", "Horizontal flips swap left and right (a mirror). Vertical flips turn the image upside-down without rotating it — text ends up reversed top-to-bottom."),
         ("Combine with rotation", "You can rotate and flip in the same pass — the rotation buttons are right there.")],
    steps=[("Choose", "tick horizontal, vertical, or both."), ("Upload", "drop your image(s)."), ("Download", "pick a format and save.")],
    faq=[("Is flipping lossless?", "Yes for PNG and BMP output. JPG and WebP re-encode at your chosen quality."),
         ("Why do front-camera selfies look mirrored?", "Phones show you a mirror image while shooting but often save the un-mirrored version. A horizontal flip gives you back what you saw on screen.")],
    keywords=["flip image", "mirror image online", "flip photo"])

add("grayscale-image", category="edit",
    h1="Convert Image to Black and White", howto="How to make an image black and white", page_title=f"Black and White Image Converter — Free | {SITE['name']}",
    meta="Turn any image black and white (grayscale) online for free. No upload, instant preview, download as PNG, JPG or WebP.",
    card="Black & White", card_desc="Convert to grayscale",
    lead="Strip the colour from any photo or graphic in one step. Output as PNG, JPG or WebP — nothing leaves your browser.",
    config={"mode": "grayscale", "to": "jpg", "dropTitle": "Drop images here or click to upload", "dropSub": "Any image format — the output will be grayscale"},
    why=[("True luminance conversion", "Colours are weighted the way the human eye perceives brightness (green counts more than blue), so skin tones and skies keep their natural contrast."),
         ("Smaller files, too", "Grayscale JPGs compress noticeably better than colour ones, so you often get a size reduction for free.")],
    steps=[("Upload", "drop your image(s)."), ("Pick a format", "PNG keeps transparency; JPG is smallest for photos."), ("Download", "save the black-and-white version.")],
    faq=[("Is this the same as 'desaturate'?", "Very close — both remove colour. This uses a perceptual luminance formula, which generally looks more natural than a plain desaturation."),
         ("Can I get a sepia or tinted version?", "Not from this tool — it's grayscale only. Any image editor can tint the result afterwards.")],
    keywords=["black and white image", "grayscale image online", "convert photo to black and white"])

add("reduce-image-noise", category="edit",
    h1="Reduce Image Noise Online (Remove Grain from Photos)", howto="How to remove grain from a photo",
    page_title=f"Reduce Image Noise Online: Remove Grain From Photos Free | {SITE['name']}",
    meta="Remove grain and noise from photos online for free. Edge-preserving noise reduction with Light, Medium and Strong settings. No upload, runs in your browser.",
    card="Reduce Noise", card_desc="Remove grain from dark or grainy photos",
    lead="Smooth out the speckle in low-light and high-ISO photos while keeping edges sharp. Pick a strength, drop your photo, and save the cleaned copy as JPG, PNG or WebP. Nothing is uploaded.",
    config={"mode": "denoise", "to": "jpg", "quality": 90, "dropTitle": "Drop grainy photos here or click to upload", "dropSub": "Pick the strength first, then drop your files"},
    why=[("Edge-preserving, not a blur", "Each pixel is averaged with its neighbours, but a neighbour counts for less the more its colour differs. Flat areas such as sky and skin, where grain shows most, get smoothed, while the edge of a face, a text line or a roof stays put."),
         ("Three strengths", "Light is for mild grain from a daylight phone photo. Medium is the right starting point for most low-light shots. Strong is for heavy grain, and it will soften fine texture such as hair and fabric, so check the result before you keep it."),
         ("Smaller files as a side effect", "Grain is random detail, and random detail is expensive to store. A cleaned photo usually saves as a noticeably smaller JPG at the same quality setting. The measured numbers are further down this page."),
         ("Nothing is uploaded", "The filter runs on your own device. Photos of people, documents and private spaces never leave your browser.")],
    steps=[("Choose a strength", "start with Medium; try Light if the photo looks too soft afterwards."), ("Upload", "drop your photo(s). Large photos take a few seconds because every pixel is processed."), ("Compare and download", "open the result next to the original and save it as JPG, PNG or WebP.")],
    faq=[("Will this make a very dark photo bright?", "No. This tool removes grain, it does not change brightness. If the photo is too dark, brighten it first in your phone's editor, because brightening is what makes the noise visible, then clean it here."),
         ("Is it as good as an AI denoiser?", "No. AI denoisers in tools such as Lightroom or Photoshop learn what real detail looks like and recover more of it. This is a classic filter: it reliably reduces grain and keeps edges, but at Strong it also softens fine texture. It is a free, private, instant option, not a replacement for the best paid tools."),
         ("Does it work on screenshots or logos?", "It is built for photographs. Screenshots and logos have no grain, and smoothing them only blurs sharp edges."),
         ("Why does the result look soft?", "Every denoiser trades grain for detail, because the filter cannot always tell fine texture from noise. If it looks too soft, use a lighter strength."),
         ("Does it keep transparency?", "Yes if you save as PNG or WebP. JPG has no transparency, so transparent areas are filled with the background colour."),
         ("How long does it take?", "On our test machine, about a fifth of a second for a 0.6-megapixel image and 3 to 5 seconds for a 6-megapixel photo. A full 12-megapixel phone photo takes roughly twice that, and slower phones take longer. The page stays usable while it works.")],
    keywords=["reduce image noise", "remove grain from photo", "denoise image online", "fix grainy photo"])

for src in PDF_SOURCES:
    S = F[src]
    add(f"{src}-to-pdf", category="pdf", src=src,
        h1=f"{S['label']} to PDF Converter", howto=f"How to convert {S['label']} to PDF", page_title=f"{S['label']} to PDF Converter — Free, No Upload | {SITE['name']}",
        meta=f"Convert {S['label']} to PDF online for free. Combine multiple {S['label']} images into one PDF, choose A4/Letter/fit-to-image, no upload — runs in your browser.",
        card=f"{S['label']} → PDF", card_desc=f"Turn {S['label']} images into a PDF",
        lead=f"Turn one or many {S['label']} images into a PDF document. Choose A4, US Letter or fit-to-image pages, set margins, and download — all inside your browser.",
        config={"mode": "pdf", "from": src, "dropTitle": f"Drop {S['label']} files here or click to upload", "dropSub": "Drop several at once to combine them into one multi-page PDF"},
        why=[("Combine or separate", "By default every image you drop becomes one page of a single PDF, in the order you added them. Untick 'Combine' to get one PDF per image instead."),
             ("Print-ready sizing", "Pick A4 or Letter with a margin for documents you'll print, or 'Fit to image' for a PDF that's exactly the image's size — perfect for scans and receipts.")],
        steps=[("Set the page", "A4, Letter or fit-to-image; auto orientation picks portrait or landscape per image."), ("Upload", f"drop your {S['label']} file(s) in the order you want them."), ("Download", "one PDF, ready to send or print.")],
        faq=[("Does it keep the image quality?", "Images are embedded as JPEG at the quality you choose (90% by default — visually lossless for photos). Raise it to 100% for maximum fidelity or lower it for a smaller PDF."),
             ("Can I reorder pages?", "Pages follow the order the files are added. Drop them in the order you want, or use the file picker where you can select in sequence."),
             ("Is there a page limit?", "No hard limit — it's only bounded by your device's memory. Hundreds of typical photos are fine.")] +
            ([("What happens to transparency?", "PDF pages have a background, so transparent areas are filled with the colour you pick (white by default).")] if S["alpha"] else []),
        keywords=[f"{src} to pdf", f"convert {src} to pdf", "image to pdf"])

add("image-to-pdf", category="pdf",
    h1="Image to PDF Converter", howto="How to convert images to PDF", page_title=f"Image to PDF Converter — Free, No Upload | {SITE['name']}",
    meta="Convert any image (JPG, PNG, WebP, GIF, BMP, SVG) to PDF online for free. Combine multiple images into one PDF. No upload — runs in your browser.",
    card="Image → PDF", card_desc="Any image format to PDF",
    lead="Drop JPG, PNG, WebP, GIF, BMP or SVG files and get a PDF back. Mix formats freely — they all end up as pages of one document.",
    config={"mode": "pdf", "dropTitle": "Drop images here or click to upload", "dropSub": "Any mix of formats — drop several to combine into one PDF"},
    why=[("Every format, one PDF", "Because conversion happens in the browser, any image your browser can display can become a PDF page — including SVG and AVIF."),
         ("Nothing is uploaded", "Receipts, IDs, contracts — the sort of thing people turn into PDFs is often sensitive. Here it never leaves your device.")],
    steps=[("Set the page", "A4, Letter or fit-to-image."), ("Upload", "drop files in the order you want them."), ("Download", "one PDF, ready to go.")],
    faq=[("Can I add more pages later?", "Not to an existing PDF — but you can re-run with the full set of images any time. Merging PDFs is a different job than this tool does."),
         ("Why JPEG inside the PDF?", "JPEG keeps PDF sizes small while staying visually lossless at 90%+. Line art and text screenshots look fine at 100%.")],
    keywords=["image to pdf", "picture to pdf", "photo to pdf converter"])

add("combine-images-to-pdf", category="pdf",
    h1="Combine Images into One PDF (Merge, Reorder, Free)", howto="How to combine images into one PDF",
    page_title=f"Combine Images Into One PDF: Merge Photos and Reorder Pages, Free | {SITE['name']}",
    meta="Combine or merge photos and images (JPG, PNG, WebP and more) into one PDF online for free. Put the pages in your order, then download a single file. No upload, no sign-up.",
    card="Combine Images to PDF", card_desc="Merge many images into one PDF, in your order",
    lead="Drop all your photos or scans, arrange them in the order you want, and download one PDF. Add more images any time, move pages up or down, and remove the ones you don't need. Nothing is uploaded.",
    config={"mode": "pdf", "reorder": True, "dropTitle": "Drop your images here or click to upload", "dropSub": "Add as many as you like, then put them in order. JPG, PNG, WebP, GIF, BMP, AVIF, SVG"},
    why=[("You choose the page order", "Every image becomes one page, and you can move each one up or down before you download. Sort by file name for a folder of numbered scans, or reverse the order with one click. You see the pages in a list, so there is no guessing which photo comes first."),
         ("Mix formats in one PDF", "JPG, PNG, WebP, GIF, BMP, AVIF and SVG can all go into the same document. Because the conversion happens in your browser, anything the browser can display can be a page."),
         ("Control the size and layout", "Choose A4, US Letter or fit-to-image pages, set the orientation and margin, and use the quality slider to make the PDF smaller. For a PDF that has to fit an upload limit, lower the quality before you do anything else; page size does not change the file size."),
         ("Nothing leaves your device", "Scans of IDs, receipts, contracts and bank statements are exactly what people combine into PDFs. Here the images are processed on your own device and never uploaded.")],
    steps=[("Add your images", "drop them all at once or add more later. They appear as a list of pages."), ("Arrange them", "use the arrows to move a page up or down, remove any you do not want, or sort by file name."), ("Choose the page and download", "pick A4, Letter or fit-to-image, set the quality, and download one PDF.")],
    faq=[("How do I combine multiple images into one PDF?", "Drop all the images into the box above. Each one becomes a page, in the order shown in the list. Rearrange them if you need to, then click Download. There is nothing to install and no account needed."),
         ("Can I change the order of the pages?", "Yes. Each page in the list has up and down arrows. You can also sort the list by file name, which is useful for numbered scans, or reverse it."),
         ("Can I merge JPG and PNG images into one PDF?", "Yes. Different formats and different sizes can sit in the same PDF. With the A4 or Letter page setting each image is fitted onto a page of that size, and with fit-to-image each page matches its image."),
         ("Is there a limit on the number of images?", "There is no limit set by the site, because nothing is uploaded. The practical limit is your device's memory, so a phone will handle fewer large photos than a computer. If a very large batch is slow, combine it in two or three smaller PDFs."),
         ("How do I make the combined PDF smaller?", "Lower the quality slider. In our tests, quality 70 produced a PDF about a third of the size of the originals with little visible change, and the page size setting made no difference to file size. The measured numbers are further down this page."),
         ("Can I combine PDF files with this tool?", "No. This tool combines images into a PDF. It does not merge PDF files that already exist. If you have images, you are in the right place."),
         ("Will it reduce the quality of my images?", "Images are stored as JPEG inside the PDF. At the default quality of 90 the difference is hard to see on photos. Line art and screenshots look best at 100.")],
    keywords=["combine images into pdf", "merge images to pdf", "combine photos into one pdf", "images to one pdf"])

add("favicon-generator", category="other",
    h1="Favicon Generator", howto="How to make a favicon", page_title=f"Favicon Generator — PNG to ICO, Multi-Size | {SITE['name']}",
    meta="Generate a favicon.ico from any image online for free. Bundles 16×16, 32×32, 48×48 (and larger) into one .ico file. Transparency preserved, no upload.",
    card="Favicon Generator", card_desc="Any image → multi-size .ico",
    lead="Turn a logo or image into a proper multi-size favicon.ico. Tick the sizes you need, drop your file, done — transparency preserved.",
    config={"mode": "convert", "to": "ico", "dropTitle": "Drop your logo here or click to upload", "dropSub": "Works best with a square PNG or SVG, 256×256 or larger"},
    why=[("One file, several sizes", "Browsers pick the best-fitting size automatically from the ones bundled in the .ico — 16 px for tabs, 32 px for bookmarks, 48 px for Windows shortcuts."),
         ("Add it to your site", "Save the file as <code>favicon.ico</code> in your site's root folder and add <code>&lt;link rel=\"icon\" href=\"/favicon.ico\"&gt;</code> inside <code>&lt;head&gt;</code>.")],
    steps=[("Pick sizes", "16, 32 and 48 are pre-selected and cover nearly every case."), ("Upload", "drop a square logo — non-square images are centred with transparent padding."), ("Download", "rename to favicon.ico if needed and upload to your site.")],
    faq=[("Do I also need PNG favicons?", "Modern browsers accept a PNG via <code>&lt;link rel=\"icon\" type=\"image/png\"&gt;</code>, and iOS wants a 180×180 'apple-touch-icon' PNG. Use the Resize tool for those; the .ico covers legacy browsers and Windows."),
         ("Why does my icon look blurry?", "Start from a large, square source (256 px or more). Tiny sources upscaled into a favicon will look soft."),
         ("Which favicon format should I use?", "Use an .ico file as the baseline, because every browser reads it and it can hold several sizes in one file. Add a 180 x 180 PNG for iPhones, and an SVG if you want one sharp icon at every size. Our favicon guide explains how the three fit together and gives the exact HTML."),
         ("What size should a favicon be?", "Make the .ico with 16, 32 and 48 px, which covers tabs, bookmarks and Windows shortcuts. Google asks for a square icon whose size is a multiple of 48 px for search results, so the 48 px version matters if you want it shown there."),
         ("Where do I put the favicon file?", "Save it as favicon.ico in the root folder of your website, the one that serves your homepage, and add a link line to your page head. If you can open yoursite.com/favicon.ico directly in a browser, the file is in the right place.")],
    keywords=["favicon generator", "png to ico", "create favicon"])

add("image-to-base64", category="other",
    h1="Image to Base64 Converter", howto="How to convert an image to Base64", page_title=f"Image to Base64 — Free Data URI Converter | {SITE['name']}",
    meta="Convert an image to a Base64 data URI online for free. Copy as raw Base64, <img> tag or CSS background. No upload — runs in your browser.",
    card="Image → Base64", card_desc="Data URI for HTML/CSS",
    lead="Get a Base64 data URI for any image, with one-click copies as a raw string, an <code>&lt;img&gt;</code> tag or a CSS <code>background-image</code>.",
    config={"mode": "base64", "dropTitle": "Drop an image here or click to upload", "dropSub": "Any format — the file is encoded as-is, without re-compression"},
    why=[("When Base64 makes sense", "Inlining tiny images (icons, 1×1 pixels, small logos) saves an HTTP request. For anything over ~10 KB a normal file is faster, because Base64 is ~33% bigger and can't be cached separately."),
         ("Exactly your bytes", "The image isn't re-encoded — the data URI contains your original file byte-for-byte, so quality is untouched.")],
    steps=[("Upload", "drop or pick an image."), ("Copy", "choose raw Base64, data URI, HTML tag or CSS."), ("Paste", "into your HTML, CSS, JSON or code.")],
    faq=[("Why is the output bigger than my file?", "Base64 represents every 3 bytes as 4 characters, so it's always about 33% larger. That's inherent to the encoding."),
         ("Is there a size limit?", "No hard limit, but very large images produce very large strings that are awkward to paste. Keep inlined images small."),
         ("How do I use a Base64 image in HTML?", "Copy the data URI and paste it into the src of an image tag, for example <code>&lt;img src=\"data:image/png;base64,...\"&gt;</code>. The tool can copy the whole tag for you."),
         ("How do I use a Base64 image in CSS?", "Use it as a background: <code>background-image: url(\"data:image/png;base64,...\")</code>. The tool has a button that copies the CSS line ready to paste."),
         ("Does Base64 make my page slower?", "For a very small icon it can make the page faster, because it saves a separate request. For larger images it usually makes it slower, because the text is about a third bigger than the file, it is loaded with the page, and the browser cannot cache it separately. A 13 KB PNG becomes roughly 17 KB of Base64 text, for example.")],
    keywords=["image to base64", "base64 image encoder", "data uri generator"])

CATEGORIES = [
    ("convert", "Convert", "Change one image format into another — 28 conversions, every one in your browser."),
    ("compress", "Compress", "Shrink file sizes with real, tunable compression — including true palette-based PNG optimisation."),
    ("edit", "Edit", "Resize, rotate, flip and recolour without opening an editor."),
    ("pdf", "Image to PDF", "Turn one or many images into a print-ready PDF."),
    ("other", "Developer tools", "Favicons and Base64 for people building websites."),
]
POPULAR = ["png-to-jpg", "jpg-to-png", "webp-to-png", "png-to-webp", "compress-jpg", "compress-png", "jpg-to-pdf", "resize-image", "favicon-generator"]

# =====================================================================
# 4. RELATED-TOOL LINKS (the interlinking that matters for SEO)
# =====================================================================
def related_for(t):
    out = []
    def push(slug):
        if slug in TOOLS and slug != t["slug"] and slug not in out: out.append(slug)
    if t["category"] == "convert":
        for s, d in CONVERSIONS:
            if s == t["src"] and d != t["dst"]: push(f"{s}-to-{d}")
        for s, d in CONVERSIONS:
            if d == t["dst"] and s != t["src"]: push(f"{s}-to-{d}")
        push(f"compress-{t['dst']}"); push(f"{t['src']}-to-pdf"); push("resize-image")
        if t["dst"] == "ico": push("favicon-generator")
    elif t["category"] == "compress":
        f_ = t["fmt"]
        if t.get("target_kb"):
            for k in TARGETS: push(f"compress-image-to-{k}kb")
            push("compress-jpg"); push("resize-image"); push("png-to-jpg")
        push(f"{f_}-to-webp"); push(f"{f_}-to-jpg"); push("resize-image")
        for x in ["jpg", "png", "webp"]: push(f"compress-{x}")
        push(f"{f_}-to-pdf")
    elif t["category"] == "edit":
        for x in ["crop-image", "passport-photo-maker", "resize-image", "crop-image", "passport-photo-maker", "reduce-image-noise", "rotate-image", "flip-image", "grayscale-image"]: push(x)
        push("compress-jpg"); push("png-to-jpg"); push("jpg-to-png"); push("image-to-pdf")
    elif t["category"] == "pdf":
        for x in ["combine-images-to-pdf", "jpg-to-pdf", "png-to-pdf", "webp-to-pdf", "image-to-pdf"]: push(x)
        push("compress-jpg"); push("resize-image"); push("png-to-jpg")
    else:
        push("png-to-ico"); push("svg-to-ico"); push("resize-image"); push("png-to-webp"); push("image-to-base64"); push("favicon-generator"); push("compress-png")
    return out[:9]

# =====================================================================
# 5. HTML BUILDING BLOCKS
# =====================================================================
CSS = (SRC / "styles.css").read_text(encoding="utf-8")
ENGINE = (SRC / "engine.js").read_text(encoding="utf-8")
esc = html.escape

def ad(slot, extra_class=""):
    if ADS["enabled"]:
        return (f'<div class="ad"><ins class="adsbygoogle" style="display:block" data-ad-client="{ADS["client"]}" '
                f'data-ad-slot="{ADS["slots"][slot]}" data-ad-format="auto" data-full-width-responsive="true"></ins>'
                f'<script>(adsbygoogle=window.adsbygoogle||[]).push({{}});</script></div>')
    if not ADS.get("placeholders"): return ""
    labels = {"top": "Ad — responsive leaderboard (top)", "mid": "Ad — responsive rectangle (after tool)", "side": "Ad — 300×600 sidebar (desktop only)", "bottom": "Ad — responsive (bottom)"}
    return f'<div class="ad"><div class="ad-placeholder {extra_class}">{labels[slot]}<br><small>Set ADS.enabled = True in build.py once approved</small></div></div>'

def ads_client_real():
    c = ADS.get("client", "")
    return bool(re.fullmatch(r"ca-pub-\d{10,20}", c))

def head_scripts():
    s = ""
    if (ADS["enabled"] or ADS.get("verify")) and ads_client_real():
        s += f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADS["client"]}" crossorigin="anonymous"></script>\n'
    if ANALYTICS["ga4"]:
        s += (f'<script async src="https://www.googletagmanager.com/gtag/js?id={ANALYTICS["ga4"]}"></script>\n'
              f'<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag("js",new Date());gtag("config","{ANALYTICS["ga4"]}");</script>\n')
    return s

THEME_BOOT = """<script>(function(){try{var t=localStorage.getItem('theme');if(t)document.documentElement.setAttribute('data-theme',t);}catch(e){}})();</script>"""

SITE_JS = """<script>
(function(){
  if(location.protocol==='file:'){var up=/\\/blog\\/[^\\/]*$/.test(location.pathname)?'../':'';[].forEach.call(document.querySelectorAll('a[href^="/"]'),function(a){var h=a.getAttribute('href');if(h.indexOf('//')===0)return;var m=h.match(/^\\/([a-z0-9\\-\\/]*)(#.*)?$/);if(m){var t=m[1]||'index';if(t===''||t.slice(-1)==='/')t+='index';a.setAttribute('href',up+t+'.html'+(m[2]||''));}});}
  var b=document.getElementById('themeBtn');if(b){b.addEventListener('click',function(){var h=document.documentElement;var dark=h.getAttribute('data-theme')==='dark'||(!h.getAttribute('data-theme')&&matchMedia('(prefers-color-scheme: dark)').matches);var n=dark?'light':'dark';h.setAttribute('data-theme',n);try{localStorage.setItem('theme',n);}catch(e){}});}
  var m=document.getElementById('menuBtn'),l=document.getElementById('navLinks');if(m&&l){m.addEventListener('click',function(){l.classList.toggle('open');m.setAttribute('aria-expanded',l.classList.contains('open'));});l.addEventListener('click',function(e){if(e.target.closest('a')){l.classList.remove('open');m.setAttribute('aria-expanded','false');}});}
  var s=document.getElementById('toolSearch');if(s){var cards=[].slice.call(document.querySelectorAll('.tool-card')),cats=[].slice.call(document.querySelectorAll('.cat')),none=document.getElementById('noResults');
    s.addEventListener('input',function(){var q=s.value.trim().toLowerCase();var any=false;cards.forEach(function(c){var hit=!q||c.textContent.toLowerCase().indexOf(q)>-1||(c.getAttribute('data-k')||'').indexOf(q)>-1;c.style.display=hit?'':'none';if(hit)any=true;});
    cats.forEach(function(c){c.style.display=[].some.call(c.querySelectorAll('.tool-card'),function(x){return x.style.display!=='none';})?'':'none';});if(none)none.style.display=any?'none':'block';});}
})();
</script>"""

import base64 as _b64, mimetypes as _mt
def logo_data_uri():
    f = SITE.get("logo_file")
    if not f: return ""
    path = ROOT / f
    if not path.exists():
        print(f"warning: logo_file {f} not found — using letter-mark"); return ""
    mime = _mt.guess_type(str(path))[0] or "image/png"
    if mime == "image/svg+xml": mime = "image/svg+xml"
    return "data:" + mime + ";base64," + _b64.b64encode(path.read_bytes()).decode()

def logo_html():
    a, b = SITE.get("logo") or (SITE["name"], "")
    uri = logo_data_uri()
    text = f'<span>{esc(a)}<span class="grad">{esc(b)}</span></span>' if (SITE.get("logo_show_text", True) or not uri) else ""
    mark = f'<img class="logo-img" src="{uri}" alt="{esc(SITE["name"])} logo" width="28" height="28">' if uri else f'<span class="logo-mark">{esc(a[:1] or SITE["name"][:1])}</span>'
    return mark + text

def favicon_html():
    uri = logo_data_uri()
    if uri: return f'<link rel="icon" href="{uri}"><link rel="apple-touch-icon" href="/apple-touch-icon.png">'
    letter = esc((SITE.get("logo") or [SITE["name"]])[0][:1])
    return ('<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=\'http://www.w3.org/2000/svg\' viewBox=\'0 0 32 32\'%3E%3Crect width=\'32\' height=\'32\' rx=\'8\' fill=\'%236366f1\'/%3E%3Ctext x=\'16\' y=\'22\' font-size=\'18\' font-weight=\'900\' font-family=\'sans-serif\' text-anchor=\'middle\' fill=\'white\'%3E' + letter + '%3C/text%3E%3C/svg%3E">')

SOCIAL_ICONS = {
    "x": '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M18.9 2H22l-7.4 8.5L23 22h-6.8l-5.3-6.9L4.8 22H1.7l7.9-9L1 2h7l4.8 6.3L18.9 2zm-1.2 18h1.9L7.4 3.9H5.4L17.7 20z"/></svg>',
    "facebook": '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M13.5 22v-8h2.7l.4-3.2h-3.1V8.8c0-.9.3-1.6 1.6-1.6h1.7V4.3c-.3 0-1.3-.1-2.5-.1-2.5 0-4.1 1.5-4.1 4.2v2.4H7.4V14h2.8v8h3.3z"/></svg>',
    "instagram": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor"/></svg>',
    "linkedin": '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M6.9 8.5H3.5V21h3.4V8.5zM5.2 3a2 2 0 100 4 2 2 0 000-4zM21 13.3c0-3.6-1.9-5.2-4.5-5.2-2 0-2.9 1.1-3.4 1.9V8.5H9.7V21h3.4v-6.6c0-1.7.3-3.4 2.5-3.4 2.1 0 2.1 2 2.1 3.5V21H21v-7.7z"/></svg>',
    "github": '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 2a10 10 0 00-3.2 19.5c.5.1.7-.2.7-.5v-1.9c-2.8.6-3.4-1.2-3.4-1.2-.4-1.1-1.1-1.4-1.1-1.4-.9-.6.1-.6.1-.6 1 .1 1.5 1 1.5 1 .9 1.6 2.4 1.1 3 .9.1-.7.4-1.1.6-1.4-2.2-.3-4.6-1.1-4.6-5 0-1.1.4-2 1-2.7-.1-.3-.4-1.3.1-2.7 0 0 .8-.3 2.8 1a9.5 9.5 0 015 0c1.9-1.3 2.8-1 2.8-1 .5 1.4.2 2.4.1 2.7.6.7 1 1.6 1 2.7 0 3.9-2.4 4.7-4.6 5 .4.3.7.9.7 1.9v2.8c0 .3.2.6.7.5A10 10 0 0012 2z"/></svg>',
    "youtube": '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M23 7.2c-.3-1-1-1.8-2-2C19.2 4.7 12 4.7 12 4.7s-7.2 0-9 .5c-1 .3-1.7 1-2 2C.5 9 .5 12 .5 12s0 3 .5 4.8c.3 1 1 1.8 2 2 1.8.5 9 .5 9 .5s7.2 0 9-.5c1-.3 1.7-1 2-2 .5-1.8.5-4.8.5-4.8s0-3-.5-4.8zM9.8 15.1V8.9l6 3.1-6 3.1z"/></svg>',
}
def social_links(cls="social"):
    items = [(k, v) for k, v in SITE.get("social", {}).items() if v]
    if not items: return ""
    return f'<div class="{cls}">' + "".join(f'<a href="{esc(v)}" target="_blank" rel="noopener" aria-label="{k}" title="{k}">{SOCIAL_ICONS.get(k, k)}</a>' for k, v in items) + "</div>"

ICON = {
    "crop": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 2v14a2 2 0 0 0 2 2h14"/><path d="M18 22V8a2 2 0 0 0-2-2H2"/></svg>',
    "convert": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7h11l-3-3M20 17H9l3 3"/><rect x="3" y="11" width="7" height="6" rx="1.5"/><rect x="14" y="7" width="7" height="6" rx="1.5"/></svg>',
    "compress": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 14h5v5M20 10h-5V5M14 10l6-6M4 20l6-6"/></svg>',
    "resize": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="3"/><path d="M14 10l5-5M15 5h4v4M10 14l-5 5M9 19H5v-4"/></svg>',
    "rotate": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-3-6.7"/><path d="M21 3v5h-5"/></svg>',
    "flip": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v18"/><path d="M8 7H4v10h4M16 7h4v10h-4" /></svg>',
    "bw": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor"/></svg>',
    "pdf": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h6"/></svg>',
    "favicon": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/></svg>',
    "code": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m8 8-4 4 4 4M16 8l4 4-4 4M14 4l-4 16"/></svg>',
    "lock": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>',
    "bolt": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M13 2 4 14h7l-1 8 9-12h-7z"/></svg>',
    "layers": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m12 3 9 5-9 5-9-5z"/><path d="m3 13 9 5 9-5M3 17l9 5 9-5"/></svg>',
    "gift": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="8" width="18" height="4" rx="1"/><path d="M5 12v8a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-8M12 8v13M12 8c-2-3-6-3-6-1s4 1 6 1zm0 0c2-3 6-3 6-1s-4 1-6 1z"/></svg>',
    "check": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="m5 12 4 4L19 7"/></svg>',
    "arrow": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
    "upload": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v12M7 8l5-5 5 5M5 21h14a2 2 0 0 0 2-2v-5a2 2 0 0 0-2-2h-1.26a8 8 0 1 0-15.48 0H5a2 2 0 0 0-2 2v5a2 2 0 0 0 2 2Z"/></svg>',
}
def tool_icon(t):
    m = {"compress": "compress", "pdf": "pdf"}
    if t["category"] in m: return ICON[m[t["category"]]]
    return ICON.get({"resize-image": "resize", "rotate-image": "rotate", "flip-image": "flip", "grayscale-image": "bw", "reduce-image-noise": "layers", "crop-image": "crop", "passport-photo-maker": "crop", "favicon-generator": "favicon", "image-to-base64": "code"}.get(t["slug"], "convert"))

FONT_LINK = '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">'

def header(current=""):
    links = [("index.html#convert", "Convert"), ("index.html#compress", "Compress"), ("index.html#edit", "Edit"), ("index.html#pdf", "PDF"), ("blog/index.html", "Blog"), ("index.html#all-tools", "All tools")]
    cur = ' aria-current="page"'
    a = "".join(f'<a href="{h}"{cur if h == current else ""}>{t}</a>' for h, t in links)
    return f'''<header class="site"><div class="nav">
  <a class="logo" href="index.html">{logo_html()}</a>
  <nav class="links" id="navLinks" aria-label="Main">{a}<a class="mobile-cta" href="png-to-jpg.html">Convert an image →</a></nav>
  <a class="btn btn-primary nav-cta" href="png-to-jpg.html">Convert an image {ICON["arrow"]}</a>
  <button class="theme-btn" id="themeBtn" aria-label="Toggle dark mode" title="Toggle dark mode"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M12 3a9 9 0 1 0 9 9c0-.5 0-1-.1-1.4A7 7 0 0 1 12 3z"/></svg></button>
  <button class="theme-btn menu-btn" id="menuBtn" aria-label="Menu" aria-expanded="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg></button>
</div></header>'''

def footer():
    def col(title, slugs):
        items = "".join(f'<li><a href="{s}.html">{esc(TOOLS[s]["card"])}</a></li>' for s in slugs if s in TOOLS)
        return f"<div><h3>{title}</h3><ul>{items}</ul></div>"
    convert = ["png-to-jpg", "jpg-to-png", "webp-to-png", "png-to-webp", "jpg-to-webp", "webp-to-jpg", "gif-to-png", "svg-to-png", "avif-to-jpg", "bmp-to-png"]
    compress = ["compress-jpg", "compress-png", "compress-webp", "compress-image-to-50kb", "compress-image-to-100kb", "resize-image", "reduce-image-noise", "rotate-image", "flip-image", "grayscale-image"]
    pdf = ["combine-images-to-pdf", "jpg-to-pdf", "png-to-pdf", "webp-to-pdf", "image-to-pdf", "favicon-generator", "image-to-base64"]
    return f'''<footer class="site"><div class="foot">
  <div class="about"><a class="logo" href="index.html">{logo_html()}</a><p>{esc(SITE["tagline"])}. Nothing you drop here is ever uploaded — every tool runs on your own device.</p><a class="fmail" href="mailto:{SITE["contact_email"]}">{esc(SITE["contact_email"])}</a>{social_links()}</div>
  {col("Convert", convert)}{col("Compress &amp; edit", compress)}{col("PDF &amp; developer", pdf)}
  <div><h3>Company</h3><ul><li><a href="blog/index.html">Blog</a></li><li><a href="about.html">About</a></li><li><a href="contact.html">Contact</a></li><li><a href="privacy-policy.html">Privacy policy</a></li><li><a href="terms.html">Terms</a></li><li><a href="/sitemap.xml">Sitemap</a></li>{f'<li><a href="{SITE["repo"]}" target="_blank" rel="noopener">Source code</a></li>' if SITE.get("repo") else ""}</ul></div>
</div><div class="foot-bottom"><div class="container"><span>© {SITE["year"]} {esc(SITE["name"])} · All processing happens in your browser.</span>{credit()}</div></div></footer>'''

def credit():
    d = SITE.get("designer") or {}
    if not d.get("name"): return ""
    if d.get("url"): return f'<span>Designed &amp; developed by <a href="{esc(d["url"])}" target="_blank" rel="noopener">{esc(d["name"])}</a></span>'
    return f'<span>Designed &amp; developed by {esc(d["name"])}</span>'

import re as _re
def clean(html_text):
    """Rewrite X.html links to /X when CLEAN_URLS is on (canonical, og:url, JSON-LD and sitemap included)."""
    if not CLEAN_URLS: return html_text
    def _strip_index(name):
        if name == "index": return ""
        if name.endswith("/index"): return name[:-5]   # blog/index -> blog/
        return name
    def link(m):
        name, frag = m.group(1), m.group(2) or ""
        return 'href="/' + _strip_index(name) + frag + '"'
    html_text = _re.sub(r'href="([a-z0-9\-/]+)\.html(#[^"]*)?"', link, html_text)
    dom = _re.escape(SITE["domain"])
    html_text = _re.sub(dom + r'/([a-z0-9\-/]+)\.html', lambda m: SITE["domain"] + "/" + _strip_index(m.group(1)), html_text)
    return html_text

def page_shell(*, title, meta, path, body, jsonld=None, current="", noindex=False, engine=False, og_image=None):
    og_url = SITE["domain"] + (og_image or "/og-image.png")
    canonical = f'{SITE["domain"]}/{path}' if path != "index.html" else SITE["domain"] + "/"
    ld = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in (jsonld or []))
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(meta)}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="website"><meta property="og:site_name" content="{esc(SITE["name"])}"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(meta)}"><meta property="og:url" content="{canonical}">
<meta property="og:image" content="{og_url}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{esc(title)}"><meta name="twitter:description" content="{esc(meta)}"><meta name="twitter:image" content="{og_url}">
<meta name="robots" content="{"noindex" if noindex else "index,follow,max-image-preview:large"}">
<meta name="theme-color" content="#6366f1">
{FONT_LINK}
{favicon_html()}
{THEME_BOOT}
{head_scripts()}<style>{CSS}</style>
{ld}
</head>
<body>
{header(current)}
{body}
{footer()}
{SITE_JS}
{"<script>" + ENGINE + "</script>" if engine else ""}
</body>
</html>'''

def _shell_clean(fn):
    def wrapped(*a, **k): return clean(fn(*a, **k))
    return wrapped
page_shell = _shell_clean(page_shell)

def breadcrumb(items):
    lis = "".join(f'<li><a href="{h}">{esc(t)}</a></li>' if h else f"<li>{esc(t)}</li>" for t, h in items)
    return f'<ol class="crumbs">{lis}</ol>'

_ART_CACHE = []
def site_articles():
    if not _ART_CACHE: _ART_CACHE.append(blogmod.load_articles(ROOT))
    return _ART_CACHE[0]

# Fallback guide per tool category, so every tool page links to at least one relevant guide.
CATEGORY_GUIDE = {"convert": "best-image-format-for-web", "compress": "reduce-image-file-size",
                  "edit": "reduce-image-file-size", "pdf": "convert-images-to-pdf", "other": "favicon-size-guide"}

def guides_for(t, limit=3):
    arts = {a["slug"]: a for a in site_articles()}
    out = [a for a in site_articles() if t["slug"] in a.get("tools", [])]
    fb = arts.get(CATEGORY_GUIDE.get(t["category"]))
    if fb and fb not in out: out.append(fb)
    return out[:limit]

def cover_url(a): return f'/blog/img/{a["slug"]}.jpg'

def post_card(a, lg=False, show_date=False):
    meta = (f'{_fmt_date(a["date"])} · ' if show_date else "") + f'{a["minutes"]} min read'
    return (f'<a class="post-card{" lg" if lg else ""}" href="blog/{a["slug"]}.html">'
            f'<img class="pc-img" src="{cover_url(a)}" width="1200" height="630" alt="" loading="lazy" decoding="async">'
            f'<div class="pc-body"><div class="t">{esc(a["h1"])}</div><div class="d">{esc(a["excerpt"])}</div><div class="m">{meta}</div></div></a>')


# Measured results shown on the busiest tool pages (numbers from our own benchmark run through the real pages in headless Chromium).
def _mr(intro, rows, link_slug, link_text, note):
    body = "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in rows)
    return (f'<section class="section"><h2>What we measured</h2><p>{intro}</p>'
            f'<div class="table-wrap"><table><thead><tr><th>Setting</th><th>Result</th></tr></thead><tbody>{body}</tbody></table></div>'
            f'<p>{note} Full method and numbers: <a href="blog/{link_slug}.html">{link_text}</a>.</p></section>')

TOOL_EXTRA = {
    "png-to-jpg": _mr("We converted five photographs from PNG to JPG with this tool at different quality settings and compared the file sizes with the original PNGs.",
        [("Quality 100", "67% of the PNG size"), ("Quality 95", "23% of the PNG size"), ("Quality 90", "16% of the PNG size"),
         ("Quality 85 (default)", "12.5% of the PNG size"), ("Quality 40", "5% of the PNG size")],
        "jpg-vs-webp-quality-settings", "JPG vs WebP quality settings, measured",
        "Quality 85 to 90 is the sweet spot for photos; above 95 you pay a lot of bytes for differences you cannot see."),
    "compress-png": _mr("This tool reduces a PNG to a palette of up to 256 colours. We ran four kinds of image through it at the default settings.",
        [("Photos (average of 5)", "599 KB to 187 KB, but visibly banded (quality score 0.87)"), ("Website screenshot", "292 KB to 154 KB (score 0.97)"),
         ("Text-heavy page", "234 KB to 117 KB (score 0.999, effectively identical)"), ("Bar chart", "21 KB to 15 KB (score 0.999)")],
        "png-vs-jpg-vs-webp-tested", "PNG vs JPG vs WebP, what we measured",
        "Palette compression suits screenshots, text and charts. For photographs, convert to JPG or WebP instead."),
    "png-to-pdf": _mr("We combined five photographs saved as PNG (2,924 KB in total) into one PDF with this page, then changed the quality setting.",
        [("Quality 90 (default)", "476 KB, 84% smaller than the PNG files"), ("Quality 70", "230 KB"), ("Quality 50", "160 KB"),
         ("A4 page vs fit to image", "12 bytes apart; page size does not change file size"), ("Pages", "5, one per image, in the order you added them")],
        "image-to-pdf-file-size", "how big will your image PDF be",
        "The PDF is much smaller than the PNGs because each page is stored as a JPG. PNG transparency is filled with white."),
    "webp-to-pdf": _mr("We combined the same five photographs saved as WebP (239 KB in total) into one PDF with this page, then changed the quality setting.",
        [("Quality 90 (default)", "438 KB, about 1.8 times the WebP files"), ("Quality 70", "221 KB, about the same as the WebP files"), ("Quality 50", "155 KB"),
         ("A4 page vs fit to image", "12 bytes apart; page size does not change file size")],
        "image-to-pdf-file-size", "how big will your image PDF be",
        "WebP is a very efficient format, so a PDF made from WebP photos is usually larger than the WebP files themselves. If the PDF has to stay small, use quality 70."),
    "jpg-to-pdf": _mr("We combined five photographs (715 KB of JPEG files in total) into one PDF at three quality settings.",
        [("Quality 90 (default)", "512 KB, 72% of the sources"), ("Quality 70", "231 KB, 32% of the sources"), ("Quality 50", "160 KB, 22% of the sources"),
         ("A4 page vs fit to image", "12 bytes apart; page size does not change file size")],
        "image-to-pdf-file-size", "how big will your image PDF be",
        "Lower the quality, not the page size, when a PDF has to fit an upload limit."),
    "webp-to-png": _mr("We converted a WebP photo to PNG with this tool and compared it with the original pixel by pixel.",
        [("Image size and format", "Same dimensions, valid PNG file"), ("Visible pixels", "Differ by at most 2 levels out of 255"),
         ("Transparency", "Alpha channel identical to the source"), ("File size", "PNG is much larger than WebP (lossless storage)")],
        "image-converter-accuracy-test", "image converter accuracy test",
        "A PNG made from a WebP cannot recover detail the WebP already discarded, it only stores it losslessly."),
    "resize-image": _mr("We resized five JPEG photos (quality 95) to smaller widths and compared the file size with the original.",
        [("75% of the width", "30% of the original size"), ("50% of the width", "16% of the original size"), ("25% of the width", "6% of the original size"),
         ("50% width, then compress to 70%", "12% of the original size")],
        "resize-vs-compress-image-file-size", "resize vs compress, measured",
        "Halving the width leaves a quarter of the pixels, which is why resizing saves more than turning the quality slider down."),
    "compress-jpg": _mr("We ran five JPEG photos (saved at quality 95) through this compressor.",
        [("Quality 85", "53% of the original size"), ("Quality 70", "35% of the original size"), ("Quality 60", "28% of the original size")],
        "resize-vs-compress-image-file-size", "resize vs compress, measured",
        "If the image is much larger than where it will be displayed, resizing first saves more than compression alone."),
    "reduce-image-noise": _mr("We added synthetic grain to five photographs (random noise of two strengths, so we know exactly what the clean picture looked like), ran them through this page, saved the result as JPG at quality 90 and scored it against the clean original. Higher PSNR and SSIM mean closer to the clean photo. Real camera noise is different from synthetic noise, so treat this as a controlled test, not a promise.",
        [("Mild grain: before cleaning", "PSNR 31.8, SSIM 0.76"), ("Mild grain: Light / Medium / Strong", "PSNR 34.3 / 34.3 / 32.7, SSIM 0.88 / 0.90 / 0.86"),
         ("Heavy grain: before cleaning", "PSNR 26.0, SSIM 0.52"), ("Heavy grain: Light / Medium / Strong", "PSNR 27.5 / 30.0 / 31.2, SSIM 0.59 / 0.73 / 0.82"),
         ("File size at quality 90, mild grain", "24% / 39% / 48% smaller (Light / Medium / Strong)"), ("File size at quality 90, heavy grain", "9% / 26% / 43% smaller")],
        "how-to-fix-grainy-photos", "how to fix grainy photos",
        "On mild grain Light and Medium scored the same on PSNR and Medium was higher on SSIM; on heavy grain Strong won on every photo. Strong on mild grain removed real detail and scored lower."),
    "combine-images-to-pdf": _mr("We combined five photographs (715 KB of JPEG files in total) into one PDF with this engine at three quality settings.",
        [("Quality 90 (default)", "512 KB, 72% of the sources"), ("Quality 70", "231 KB, 32% of the sources"), ("Quality 50", "160 KB, 22% of the sources"),
         ("A4 page vs fit to image", "12 bytes apart; page size does not change file size")],
        "image-to-pdf-file-size", "how big will your image PDF be",
        "Lower the quality, not the page size, when a combined PDF has to fit an upload limit."),
    "avif-to-jpg": _mr("We made five AVIF files from photographs (up to 1600 pixels wide, AVIF quality 60) and converted each one to JPG with this page at the default 85% quality.",
        [("Size of the JPG compared with the AVIF", "1.7 to 2.2 times bigger"), ("Average across the five photos", "1.9 times bigger"),
         ("Output file type", "A valid JPEG every time"), ("Typical example", "22 KB AVIF became a 49 KB JPG")],
        "best-image-format-for-web", "the best image format for the web",
        "AVIF is smaller, but JPG opens in every app, form and email client."),
    "avif-to-png": _mr("We made five AVIF files from photographs (up to 1600 pixels wide, AVIF quality 60) and converted each one to PNG with this page.",
        [("Size of the PNG compared with the AVIF", "16 to 19 times bigger"), ("Pixels compared with the AVIF decoded by an image library", "Identical in all five files"),
         ("Output file type", "A valid PNG every time"), ("Typical example", "22 KB AVIF became a 428 KB PNG")],
        "best-image-format-for-web", "the best image format for the web",
        "PNG is lossless, so it keeps every pixel exactly, but photographs make very large PNG files. Use JPG when size matters."),
    "favicon-generator": _mr("We made icon files from an 800 x 500 PNG logo with this page and read the result with an image library.",
        [("Default sizes: 16, 32 and 48 px", "3.7 KB in one .ico file"), ("All six sizes: 16, 32, 48, 64, 128 and 256 px", "21.1 KB in one .ico file"),
         ("Sizes found inside the file", "Exactly the ones that were ticked")],
        "favicon-size-guide", "favicon sizes and formats explained",
        "The three default sizes cover browser tabs, bookmarks and Windows shortcuts. Adding 128 and 256 px makes the file about six times larger, so tick them only if you need them."),
    "png-to-ico": _mr("We converted a 640 x 420 PNG into an icon file with this tool and opened the result with an image library.",
        [("Sizes inside the ICO", "16 x 16, 32 x 32 and 48 x 48"), ("File size", "5.8 KB")],
        "favicon-size-guide", "favicon size guide",
        "One ICO file with several sizes covers browser tabs, bookmarks and desktop shortcuts."),
}

_BIG = {20: ("512 x 342", "51%"), 50: ("931 x 621", "52%"), 100: ("1454 x 969", "51%"), 200: ("2251 x 1501", "56%"), 500: ("4000 x 2667 (unchanged)", "58%")}
for _k, (_dims, _q) in _BIG.items():
    TOOL_EXTRA[f"compress-image-to-{_k}kb"] = _mr(
        f"We took a 4000 x 2667 camera-style photo ({'2.15 MB'}, a real photograph enlarged with sensor-style noise) and ran it through this tool.",
        [("Target", f"{_k} KB or less"), ("Result", "under the limit, checked in the real page"), ("Dimensions", _dims), ("JPG quality used", _q)],
        "compress-image-to-specific-size-kb", "how to compress an image to a specific size",
        "The tool lowers quality first and shrinks pixels only when it has to.")

TOOL_EXTRA["india-passport-photo"] = (
    '<section class="section"><h2>What the Indian notices say, and what they leave out</h2>'
    '<p>We read the Passport Seva 2.0 notices of several Indian missions in December 2026. This is what they state, and where.</p>'
    '<div class="table-wrap"><table><thead><tr><th>Requirement</th><th>What we found</th></tr></thead><tbody>'
    '<tr><td>Who uploads the photo</td><td>The applicant, from 1 December 2025 (Doha, Gaborone and Bern notices)</td></tr>'
    '<tr><td>Size and colour</td><td>630×810 pixels, in colour (Gaborone notice)</td></tr>'
    '<tr><td>Face size</td><td>80 to 85% of the photograph (Gaborone notice)</td></tr>'
    '<tr><td>Background</td><td>White, or uniform and preferably white, depending on the mission</td></tr>'
    '<tr><td>File size</td><td>Not more than 250 KB in the Bern and Kuwait notices. Not stated in the Gaborone and Doha notices we read</td></tr>'
    '<tr><td>Printed size in mm</td><td>Not stated in the notices we read for the digital upload</td></tr>'
    '</tbody></table></div>'
    '<p>Missions word these differently and rules change, so use the notice for your own application. Sources and the reasoning behind each line: <a href="/blog/indian-passport-photo-size">Indian passport photo size guide</a>.</p></section>')
TOOL_EXTRA["crop-photo-to-print-size"] = (
    '<section class="section"><h2>Print sizes and the pixels they need</h2>'
    '<p>Every size here is saved at 300 DPI, which is the inches multiplied by 300. The last column shows how much of a 3:2 camera photo is kept when it is cropped to that shape.</p>'
    '<div class="table-wrap"><table><thead><tr><th>Print size</th><th>Pixels</th><th>Centimetres</th><th>Kept from a 3:2 photo</th></tr></thead><tbody>'
    '<tr><td>2×3 in</td><td>600×900</td><td>5.1×7.6</td><td>100%</td></tr>'
    '<tr><td>2.5×3.5 in (wallet)</td><td>750×1050</td><td>6.4×8.9</td><td>93%</td></tr>'
    '<tr><td>4×6 in</td><td>1200×1800</td><td>10.2×15.2</td><td>100%</td></tr>'
    '<tr><td>5×7 in</td><td>1500×2100</td><td>12.7×17.8</td><td>93%</td></tr>'
    '<tr><td>8×10 in</td><td>2400×3000</td><td>20.3×25.4</td><td>83%</td></tr>'
    '<tr><td>11×14 in</td><td>3300×4200</td><td>27.9×35.6</td><td>85%</td></tr>'
    '</tbody></table></div>'
    '<p>A phone photo is 4:3, so a 4×6 print removes about 11% of it. Shops also disagree about what "wallet size" means. Details and sources: <a href="/blog/photo-print-sizes-inches-cm-pixels">photo print sizes in inches, cm and pixels</a>.</p></section>')

TOOL_EXTRA["us-passport-photo"] = (
    '<section class="section"><h2>What the State Department says</h2>'
    '<p>We read the Department of State photo pages in December 2026. Here is what they state for each kind of photo.</p>'
    '<div class="table-wrap"><table><thead><tr><th>Requirement</th><th>What we found</th></tr></thead><tbody>'
    '<tr><td>Paper photo size</td><td>2×2 inches (51×51 mm)</td></tr>'
    '<tr><td>Head size</td><td>Between 1 and 1⅜ inches (25 to 35 mm), chin to top of head</td></tr>'
    '<tr><td>Colour and background</td><td>One colour photo on a plain white or off-white background, no shadows</td></tr>'
    '<tr><td>How recent</td><td>Taken within the last 6 months</td></tr>'
    '<tr><td>Editing</td><td>The original, unedited photo. No filters or digital changes</td></tr>'
    '<tr><td>Visa and DV digital file</td><td>JPEG, no more than 240 KB, square (the State Department photo tool crops to 600×600 pixels)</td></tr>'
    '</tbody></table></div>'
    '<p>Details, sources and the limits of what we could confirm: <a href="/blog/us-passport-photo-size-2x2-600x600">US passport photo size guide</a>.</p></section>')

import pair_extra as _pe
TOOL_EXTRA.update(_pe.BLOCKS)

def tool_page(t):
    cat_name = dict((c[0], c[1]) for c in CATEGORIES)[t["category"]]
    faq = [(q, a.format(site=SITE["name"])) for q, a in t["faq"] + COMMON_FAQ]
    ht = t.get("howto", "")
    why_title = t.get("why_title") or (
        "Why " + ht[7:].rstrip(".") + "?" if ht.startswith("How to ") else "Why use " + t["h1"])
    why = "".join(f'<div class="card"><h3>{h}</h3><p>{p}</p></div>' for h, p in t["why"])
    steps = "".join(f'<li><strong>{esc(s)}</strong> — {esc(r)}</li>' for s, r in t["steps"])
    faq_html = "".join(f'<details><summary>{esc(q)}</summary><p>{a}</p></details>' for q, a in faq)
    related = "".join(f'<a href="{s}.html">{esc(TOOLS[s]["card"])}</a>' for s in related_for(t))
    g = guides_for(t)
    guides_html = (f'<section class="section"><h2>Guides worth reading</h2><div class="post-grid">{"".join(post_card(a) for a in g)}</div></section>' if g else "")
    body = f'''<main><div class="layout{'' if ad("side") else ' single'}"><div>
  {breadcrumb([("Home", "index.html"), (cat_name, f"index.html#{t['category']}"), (t["card"], None)])}
  <div class="eyebrow">{esc(cat_name)}</div>
  <h1>{esc(t["h1"])}</h1>
  <p class="lead">{t["lead"]}</p>
  {ad("top")}
  <div class="tool-shell"><div id="tool" data-config='{esc(json.dumps(t["config"]))}'></div></div>
  <div class="privacy-note">{ICON["lock"].replace('viewBox', 'width="15" height="15" viewBox')} 100% private — files never leave your device.</div>
  {ad("mid", "rect")}
  <section class="section"><h2>{esc(why_title)}</h2><div class="cards">{why}</div></section>
  <section class="section"><h2>{esc(t.get("howto", "How it works"))}</h2><ol class="steps">{steps}</ol></section>
  {TOOL_EXTRA.get(t["slug"], "")}
  <section class="section faq"><h2>Frequently asked questions</h2>{faq_html}</section>
  {guides_html}
  <section class="section"><h2>Related tools</h2><div class="chips">{related}</div></section>
  {ad("bottom")}
</div>
{('<aside class="sidebar"><div class="sticky">' + ad("side", "tall") + '</div></aside>') if ad("side") else ''}
</div></main>'''
    jsonld = [
        {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": t["h1"], "applicationCategory": "MultimediaApplication",
         "operatingSystem": "Any (web browser)", "url": f'{SITE["domain"]}/{t["slug"]}.html', "description": t["meta"],
         "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}, "browserRequirements": "Requires JavaScript"},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": strip_tags(a)}} for q, a in faq]},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE["domain"] + "/"},
            {"@type": "ListItem", "position": 2, "name": cat_name, "item": f'{SITE["domain"]}/index.html#{t["category"]}'},
            {"@type": "ListItem", "position": 3, "name": t["card"], "item": f'{SITE["domain"]}/{t["slug"]}.html'}]},
    ]
    return page_shell(title=t["page_title"], meta=t["meta"], path=f'{t["slug"]}.html', body=body, jsonld=jsonld, engine=True)

def strip_tags(s):
    import re
    return re.sub(r"<[^>]+>", "", s)

def home_page():
    POP = ' <span class="tag">POPULAR</span>'
    cat_name = dict((c[0], c[1]) for c in CATEGORIES)

    def card(t, compact=False):
        k = esc(" ".join(t["keywords"]))
        if compact:
            return (f'<a class="tool-card compact" href="{t["slug"]}.html" data-k="{k}"><div class="row"><div class="ico">{tool_icon(t)}</div>'
                    f'<div><div class="t">{esc(t["card"])}</div><div class="d">{esc(t["card_desc"])}</div></div></div></a>')
        return (f'<a class="tool-card" href="{t["slug"]}.html" data-k="{k}"><div class="ico">{tool_icon(t)}</div>'
                f'<div class="t">{esc(t["card"])}{POP if t["slug"] in POPULAR else ""}</div><div class="d">{esc(t["card_desc"])}</div><span class="arrow">{ICON["arrow"]}</span></a>')

    featured = ["png-to-jpg", "compress-png", "jpg-to-pdf", "webp-to-png", "resize-image", "favicon-generator"]
    featured_html = "".join(card(TOOLS[x]) for x in featured)

    # conversion matrix: rows = source, cols = target
    sources = ["png", "jpg", "webp", "gif", "bmp", "avif", "svg", "ico"]; targets = ["png", "jpg", "webp", "bmp", "ico"]
    pairs = {(a, b) for a, b in CONVERSIONS}
    head = "".join(f"<th>{F[t]['label']}</th>" for t in targets)
    rows = ""
    for src in sources:
        cells = ""
        for dst in targets:
            if (src, dst) in pairs: cells += f'<td><a href="{src}-to-{dst}.html" title="{F[src]["label"]} to {F[dst]["label"]}" aria-label="{F[src]["label"]} to {F[dst]["label"]}">{ICON["arrow"]}</a></td>'
            else: cells += '<td><span class="na">—</span></td>'
        rows += f'<tr><th>{F[src]["label"]}<small>{esc(F[src]["full"])}</small></th>{cells}</tr>'
    matrix = f'<div class="matrix-wrap"><table class="matrix"><thead><tr><th>From ↓ &nbsp; To →</th>{head}</tr></thead><tbody>{rows}</tbody></table></div>'

    # category blocks (searchable): convert list is compact, others compact too
    blocks = ""
    for cid, cname, cdesc in CATEGORIES:
        items = [t for t in TOOLS.values() if t["category"] == cid]
        grid = "".join(card(t, compact=True) for t in items)
        blocks += f'<section class="block cat" id="{cid}"><div class="block-head"><div><div class="eyebrow">{esc(cname)}</div><h2>{esc(cname if cname.lower().endswith("tools") else cname + " tools")}</h2><p class="sub">{esc(cdesc)}</p></div></div><div class="compact-grid">{grid}</div></section>'

    faq = [
        ("Are my images really not uploaded?", "Correct. Every tool here is JavaScript running in your browser, so there is no server-side processing at all. You can load a page, disconnect from the internet, and it keeps working. The site does use standard analytics and advertising cookies, which are described in the <a href=\"privacy-policy.html\">privacy policy</a>, but your images are never part of that."),
        ("How do I convert an image from one format to another?", "Find your source format on the left of the conversion grid and the format you need across the top, then click the arrow where they meet. Drop your file, adjust the quality if you want to, and download the result. There are 28 conversions between PNG, JPG, WebP, GIF, BMP, AVIF, SVG and ICO."),
        ("Which formats are supported?", "Input: PNG, JPG, WebP, GIF, BMP, AVIF, SVG and ICO, which means anything your browser can display. Output: PNG, JPG, WebP, BMP, ICO and PDF. HEIC is not supported because browsers cannot decode it."),
        ("Will I lose quality when I convert?", "It depends on the target. PNG, BMP and ICO are lossless, so nothing more is lost. JPG and WebP are lossy, but at 85% quality the difference is invisible for most photos. In our <a href=\"blog/image-converter-accuracy-test.html\">accuracy test</a> all 28 conversions produced the correct file type and 7 of them were pixel-for-pixel identical to the source."),
        ("How do I make an image smaller?", "Use the compressors for JPG, PNG and WebP, or the resizer if the picture is larger than it needs to be. Shrinking the dimensions usually saves more than lowering quality; we measured it in <a href=\"blog/resize-vs-compress-image-file-size.html\">resize vs compress</a>."),
        ("How do I get an image under 50 KB or 100 KB for a form?", "Use one of the size-limit tools: <a href=\"compress-image-to-20kb.html\">20 KB</a>, <a href=\"compress-image-to-50kb.html\">50 KB</a>, <a href=\"compress-image-to-100kb.html\">100 KB</a>, <a href=\"compress-image-to-200kb.html\">200 KB</a> or <a href=\"compress-image-to-500kb.html\">500 KB</a>. They test different qualities and keep the highest one that fits under your limit. The <a href=\"blog/compress-image-to-specific-size-kb.html\">size-limit guide</a> has the details."),
        ("Which format should I use: PNG, JPG or WebP?", "JPG or WebP for photos, WebP for screenshots, and PNG for text, charts and anything with transparency. We tested all three on photos, screenshots, text pages and charts in <a href=\"blog/png-vs-jpg-vs-webp-tested.html\">PNG vs JPG vs WebP</a>, and the <a href=\"blog/best-image-format-for-web.html\">format guide</a> covers AVIF as well."),
        ("How do I turn images into a PDF?", "Open <a href=\"image-to-pdf.html\">Image to PDF</a>, drop several images and tick Combine to get one multi-page PDF, or use the PNG, JPG or WebP to PDF page for that format. You can pick A4, US Letter or fit-to-image pages. See <a href=\"blog/convert-images-to-pdf.html\">how to combine images into one PDF</a> and <a href=\"blog/image-to-pdf-file-size.html\">what controls the PDF size</a>."),
        ("Can I resize, rotate or flip an image?", "Yes. The edit tools resize by pixels or percentage, rotate by 90, 180 or 270 degrees, flip horizontally or vertically, and convert to grayscale. All of them work on a batch of files at once."),
        ("How do I make a favicon?", "Drop a square logo into the <a href=\"favicon-generator.html\">favicon generator</a> and pick the sizes you need, usually 16, 32 and 48 pixels. The <a href=\"blog/favicon-size-guide.html\">favicon guide</a> lists every size and the HTML to add to your site."),
        ("Is there a file size or count limit?", "No. Batch as many files as you like and download them one by one or as a ZIP. The only limit is your device's memory, so very large images are slower on a phone than on a laptop."),
        ("Does it work on my phone?", "Yes. The site is fully responsive and works in any modern mobile browser, including Chrome, Safari, Firefox and Edge."),
        ("How is this free?", "The site is supported by unobtrusive ads. There is no premium tier, no watermark and no sign-up."),
    ]
    faq_html = "".join(f'<details><summary>{esc(q)}</summary><p>{a}</p></details>' for q, a in faq)
    fmts = "".join(f"<span>{F[k]['label']}</span>" for k in ["png", "jpg", "webp", "gif", "bmp", "avif", "svg", "ico"]) + "<span>PDF</span>"
    hero_cfg = esc(json.dumps({"mode": "convert", "to": "webp", "dropTitle": "Drop an image to try it", "dropSub": "Pick a format below, get the file back instantly"}))
    ck = ICON["check"]
    arts = site_articles()
    blog_block = (f'<section class="block"><div class="block-head"><div><div class="eyebrow">From the blog</div><h2>Guides to image formats and file size</h2>'
                  f'<p class="sub">Plain-English explanations, written by the person who built the tools.</p></div><a class="more" href="blog/index.html">All guides →</a></div>'
                  f'<div class="post-grid">{"".join(post_card(a) for a in arts[:6])}</div></section>') if arts else ""

    body = f'''<main style="padding-top:0">
  <section class="hero"><div class="container"><div class="hero-grid">
    <div>
      <div class="pill-badge"><span class="dot">{ck}</span>{len(TOOLS)} free tools · no upload · no sign-up</div>
      <h1>Every image tool you need.<br><span class="grad">Private by design.</span></h1>
      <p class="sub">Convert, compress, resize and turn images into PDFs — instantly, in your browser. Your files never leave your device, because there is no server to send them to.</p>
      <div class="hero-actions"><a class="btn btn-primary btn-lg" href="#all-tools">Browse all tools {ICON["arrow"]}</a><a class="btn btn-secondary btn-lg" href="compress-png.html">Compress a PNG</a></div>
      <div class="chips hero-chips" aria-label="Popular tools"><a href="compress-image-to-100kb.html">Compress to 100 KB</a><a href="compress-image-to-50kb.html">Compress to 50 KB</a><a href="combine-images-to-pdf.html">Merge images into one PDF</a><a href="passport-photo-maker.html">Passport size photo</a><a href="crop-image.html">Crop image</a><a href="resize-image.html">Resize image</a></div>
      <div class="hero-proof"><span>{ck} No file limits</span><span>{ck} Batch + ZIP download</span><span>{ck} Runs in your browser</span><span>{ck} Free forever</span></div>
    </div>
    <div class="hero-tool"><span class="tool-label">Live demo</span><div class="tool-shell"><div id="tool" data-config='{hero_cfg}'></div></div></div>
  </div></div></section>

  <div class="strip"><div class="container">
    <div class="formats"><span class="lbl">Supports</span>{fmts}</div>
    <div class="stats"><div class="stat"><b>{len(TOOLS)}</b><small>tools</small></div><div class="stat"><b>0</b><small>uploads, ever</small></div><div class="stat"><b>100%</b><small>free</small></div><div class="stat"><b>∞</b><small>files per batch</small></div></div>
  </div></div>

  <div class="container">
    {ad("top")}
    <section class="block"><div class="block-head"><div><div class="eyebrow">Start here</div><h2>Most-used tools</h2><p class="sub">The six things people come here for most often.</p></div><a class="more" href="#convert">See all {len(TOOLS)} tools →</a></div>
      <div class="feature-grid">{featured_html}</div></section>

    <section class="block"><div class="block-head"><div><div class="eyebrow">Convert anything</div><h2>Every conversion, one grid</h2><p class="sub">Pick your source format on the left and the format you need across the top. {len(CONVERSIONS)} conversions, all in your browser.</p></div></div>
      {matrix}</section>

    <section class="block" id="all-tools" style="padding-top:56px"><div class="search"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input id="toolSearch" type="search" placeholder="Search all tools — “webp to png”, “compress”, “pdf”…" aria-label="Search tools"></div></section>
    {blocks}
    <p class="no-results" id="noResults">No tool matches that search.</p>

    <section class="block"><div class="block-head"><div><div class="eyebrow">How it works</div><h2>Three steps. No account.</h2></div></div>
      <div class="how">
        <div class="how-step"><div class="n">1</div><h3>Drop your file</h3><p>Drag it onto the box, click to browse, or paste from your clipboard. Drop several at once for batch processing.</p></div>
        <div class="how-step"><div class="n">2</div><h3>Pick the settings</h3><p>Choose a format, drag the quality slider, set a size — every option has a sensible default so you can skip this.</p></div>
        <div class="how-step"><div class="n">3</div><h3>Download</h3><p>Grab each file, or everything at once as a ZIP. Nothing was uploaded, so there is nothing to delete afterwards.</p></div>
      </div></section>

    <section class="block"><div class="block-head"><div><div class="eyebrow">Why {esc(SITE["name"])}</div><h2>Built the way image tools should be</h2></div></div>
      <div class="why">
        <div class="why-card"><div class="ico">{ICON["lock"]}</div><h3>Private by design</h3><p>Processing happens on your device with the browser's own Canvas API (plus a small open-source WebAssembly encoder for lossless WebP). No server ever sees your files — turn off Wi-Fi and it still works.</p></div>
        <div class="why-card"><div class="ico">{ICON["bolt"]}</div><h3>Instant</h3><p>No upload queue, no waiting for a download link. Conversion starts the moment you drop a file.</p></div>
        <div class="why-card"><div class="ico">{ICON["layers"]}</div><h3>Real compression</h3><p>True palette-based PNG optimisation, tunable JPG and WebP quality, and honest before/after sizes on every file.</p></div>
        <div class="why-card"><div class="ico">{ICON["gift"]}</div><h3>Free, no catch</h3><p>No account, no watermark, no file limits, no premium tier. Supported by unobtrusive ads.</p></div>
      </div></section>

    {blog_block}
    {ad("bottom")}
    <section class="block faq" style="max-width:820px"><div class="block-head"><div><div class="eyebrow">FAQ</div><h2>Questions, answered</h2></div></div>{faq_html}</section>

    <section class="cta-band"><h2>Ready when you are.</h2><p>Pick a tool, drop a file, and you're done — no sign-up, no upload, no waiting.</p><a class="btn btn-lg" href="png-to-jpg.html">Convert an image now {ICON["arrow"]}</a></section>
  </div>
</main>'''
    jsonld = [
        {"@context": "https://schema.org", "@type": "WebSite", "name": SITE["name"], "url": SITE["domain"] + "/", "description": SITE["tagline"]},
        {"@context": "https://schema.org", "@type": "Organization", "name": SITE["name"], "url": SITE["domain"] + "/", "logo": SITE["domain"] + "/og-image.png",
         "email": SITE["contact_email"], "sameAs": [v for v in SITE.get("social", {}).values() if v], "founder": author_person_ld()},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": strip_tags(a)}} for q, a in faq]},
    ]
    return page_shell(title=f'{SITE["name"]} — Free Image Converter & Compressor, No Upload',
                      meta=f"{len(TOOLS)} free image tools that run in your browser: convert PNG, JPG, WebP, GIF, BMP, AVIF, SVG; compress; resize; image to PDF; favicon. No upload, no sign-up.",
                      path="index.html", body=body, jsonld=jsonld, current="index.html#all-tools", engine=True)

def author_path(): return f'author/{SITE["author"]["slug"]}.html'
def author_url(): return f'{SITE["domain"]}/author/{SITE["author"]["slug"]}'
def author_same_as():
    A = SITE["author"]
    return [u for u in (A.get("website"), A.get("linkedin"), A.get("github"), A.get("devto")) if u]
def author_person_ld(full=False):
    A = SITE["author"]
    p = {"@type": "Person", "@id": author_url() + "#person", "name": A["name"], "url": author_url(), "sameAs": author_same_as()}
    if full:
        p.update({"jobTitle": "Web developer", "description": A["short_bio"],
                  "worksFor": {"@type": "Organization", "name": SITE["name"], "url": SITE["domain"] + "/"},
                  "knowsAbout": ["Image compression", "Image file formats (PNG, JPG, WebP, AVIF)", "Client-side web development", "JavaScript", "PDF generation in the browser"]})
    return p

def author_box():
    A = SITE["author"]
    initials = "".join(w[0] for w in A["name"].split()[:2]).upper()
    return (f'<aside class="author-box" aria-label="About the author"><div class="av" aria-hidden="true">{initials}</div>'
            f'<div><div class="lbl">Written by</div><div class="nm"><a rel="author" href="{author_path()}">{esc(A["name"])}</a></div>'
            f'<p>{esc(A["short_bio"])}</p><a class="more" href="{author_path()}">More from {esc(A["name"].split()[0])} →</a></div></aside>')

def author_page():
    A, n = SITE["author"], SITE["name"]
    arts = site_articles()
    initials = "".join(w[0] for w in A["name"].split()[:2]).upper()
    links = [("Website", A.get("website")), ("LinkedIn", A.get("linkedin")), ("GitHub", A.get("github")), ("DEV Community", A.get("devto"))]
    links_html = "".join(f'<a class="btn btn-secondary" href="{esc(u)}" target="_blank" rel="me noopener">{k}</a>' for k, u in links if u)
    cards = "".join(post_card(a, show_date=True) for a in arts)
    body = f'''<main><div class="container" style="max-width:900px">
  {breadcrumb([("Home", "index.html"), ("Blog", "blog/index.html"), (A["name"], None)])}
  <header class="author-head"><div class="av lg" aria-hidden="true">{initials}</div>
    <div><div class="eyebrow">Author</div><h1>{esc(A["name"])}</h1><p class="lead" style="margin-top:6px">{esc(A["role"])}</p>
    <div class="author-links">{links_html}</div></div></header>
  <div class="prose-body" style="max-width:72ch">
    <h2>About {esc(A["name"])}</h2>
    <p>{esc(A["name"])} is an independent web developer. He designs, builds and maintains {n}, a set of free image tools that run entirely in the browser. It started as a small converter built for his own use, after getting tired of image tools that uploaded files to a server, added a watermark, or hid the download behind a sign-up.</p>
    <p>{n} is open source under the MIT licence, so the code behind every claim on this site can be read and checked on <a href="{esc(SITE["repo"])}" target="_blank" rel="noopener">GitHub</a>. He also writes about how the tools work on <a href="{esc(A.get('devto'))}" target="_blank" rel="me noopener">DEV Community</a>: <a href="https://dev.to/ihtisham130/writing-a-real-png-compressor-in-vanilla-javascript-no-wasm-no-libraries-2amn" target="_blank" rel="noopener">writing a PNG compressor in vanilla JavaScript</a> (also on this blog as <a href="blog/png-compressor-vanilla-javascript.html">How I wrote a PNG compressor in plain JavaScript</a>) and <a href="https://dev.to/ihtisham130/chromes-lossless-webp-was-bigger-than-png-i-swapped-in-libwebp-wasm-and-measured-the-difference-2i5n" target="_blank" rel="noopener">why Chrome's lossless WebP was bigger than PNG</a> (measured in <a href="blog/webp-vs-png.html">WebP vs PNG</a>).</p>
    <h2>What he writes about</h2>
    <p>The articles on this blog cover image formats (PNG, JPG, WebP and AVIF), compressing images and getting them under a size limit, resizing, combining images into PDFs, favicons, and how online image converters handle your files. Where an article gives numbers, they come from tests described in the article itself.</p>
    <h2>How the numbers in the articles are produced</h2>
    <p>Benchmarks are run on the real {n} pages in headless Chromium. Output files are then opened with independent tools, such as Pillow for image decoding, scikit-image for quality scores (SSIM and PSNR) and a PDF library for page counts, so the tool is not marking its own homework. Each article says what was tested, on which images, and what the limits of the test are.</p>
    <h2>Get in touch</h2>
    <p>Corrections, bug reports and requests are welcome at <a href="mailto:{esc(SITE["contact_email"])}">{esc(SITE["contact_email"])}</a> or through the <a href="contact.html">contact page</a>.</p>
  </div>
  <h2 style="margin-top:44px">Articles by {esc(A["name"])}</h2>
  <div class="post-grid">{cards}</div>
</div></main>'''
    jsonld = [
        {"@context": "https://schema.org", "@type": "ProfilePage", "url": author_url(), "name": f'{A["name"]} — author at {n}',
         "mainEntity": author_person_ld(full=True)},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE["domain"] + "/"},
            {"@type": "ListItem", "position": 2, "name": "Blog", "item": f'{SITE["domain"]}/blog/'},
            {"@type": "ListItem", "position": 3, "name": A["name"], "item": author_url()}]},
    ]
    return page_shell(title=f'{A["name"]} — Author | {n}', meta=f'{A["name"]}, {A["role"].lower()}. Articles on image formats, compression and PDF, with tested numbers.',
                      path=author_path(), body=body, jsonld=jsonld)

def prose_page(path, title, meta, h1, sections, noindex=False):
    sec = "".join(f"<h2>{esc(h)}</h2>{p}" for h, p in sections)
    body = f'<main><div class="container prose" style="max-width:800px">{breadcrumb([("Home", "index.html"), (h1, None)])}<h1>{esc(h1)}</h1>{sec}</div></main>'
    return page_shell(title=title, meta=meta, path=path, body=body, noindex=noindex)

def static_pages():
    n, e, d = SITE["name"], SITE["contact_email"], SITE["domain"]
    yield "about.html", prose_page("about.html", f"About | {n}", f"{n} is a set of free image tools that run entirely in your browser.", f"About {n}", [
        ("What this is", f"<p>{n} is a collection of {len(TOOLS)} small, focused image tools — converters, compressors, a resizer, an image-to-PDF maker and a few developer utilities. Every one of them runs entirely inside your web browser.</p>"),
        ("Why 'in your browser' matters", "<p>Most online image tools upload your file to a server, process it there, and send the result back. That's slower than it needs to be, and it means a copy of your file — which might be a passport scan, a contract, a private photo — passes through someone else's infrastructure.</p><p>Here, your browser does the work using its built-in Canvas API, plus a small open-source WebAssembly encoder (libwebp) for lossless WebP that ships with the site and runs on your device. The file is read from your disk into memory, processed, and offered back as a download. It never touches a network connection. You can verify this yourself: load a tool, switch off your Wi-Fi, and it keeps working.</p>"),
        ("Open source", (f"<p>{n} is open source under the MIT licence. The complete source — the static-site generator, the client-side image engine and the test suite — is on <a href='{SITE['repo']}' target='_blank' rel='noopener'>GitHub</a>.</p><p>That means the privacy claim above is not something you have to take on trust. You can read exactly what the code does, check that there is no upload endpoint anywhere in it, and run the whole site yourself if you want to.</p>") if SITE.get("repo") else ""),
        ("How it's funded", "<p>The site is supported by ads. There's no premium tier, no sign-up, no watermark, and no limit on how many files you process.</p>"),
        # TODO: replace the paragraph below with something real and specific about you — it helps both AdSense review and search engines.
        ("Who makes it", f"<p>{n} is designed, built and maintained by <a href='author/ihtisham-khalil.html'>Ihtisham Khalil</a> (<a href='https://ihtishamkhalil.com/' target='_blank' rel='noopener'>website</a>), an independent web developer. It started as a small converter built for personal use, after getting tired of image tools that either uploaded files to a server, added a watermark, or hid the download behind a sign-up. Every tool here is added and tested by hand, and the whole site runs on a single shared engine so a fix in one place fixes every tool.</p><p>He also writes about how the tools are built on <a href='https://dev.to/ihtisham130' target='_blank' rel='noopener'>DEV Community</a>.</p><p>Questions, bug reports and format requests are welcome at <a href='mailto:{e}'>{e}</a>.</p>"),
    ])
    c = SITE.get("contact", {}); rows = [("Email", f"<a href='mailto:{e}'>{e}</a>")]
    if c.get("phone"): rows.append(("Phone", f"<a href='tel:{c['phone'].replace(' ', '')}'>{esc(c['phone'])}</a>"))
    if c.get("whatsapp"): rows.append(("WhatsApp", f"<a href='https://wa.me/{c['whatsapp']}' target='_blank' rel='noopener'>Message on WhatsApp</a>"))
    if c.get("location"): rows.append(("Location", esc(c["location"])))
    if c.get("hours"): rows.append(("Response time", esc(c["hours"])))
    d = SITE.get("designer") or {}
    if d.get("name"): rows.append(("Built by", f"<a href='{esc(d['url'])}' target='_blank' rel='noopener'>{esc(d['name'])}</a>" if d.get("url") else esc(d["name"])))
    table = "<table class='contact-table'>" + "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in rows) + "</table>"
    yield "contact.html", prose_page("contact.html", f"Contact | {n}", f"Get in touch with {n} — bug reports, feature requests and questions.", "Contact", [
        ("Get in touch", f"<p>Found a bug, want a format added, or have a question? Use any of the channels below — replies usually within a couple of days.</p>{table}{social_links('social big')}"),
        ("Before you write about a conversion problem", "<p>It helps enormously to include: which tool page you were on, your browser and version, the format and rough size of the file, and what happened (an error message, a blank result, a wrong colour…). Because nothing is uploaded, we can't see your file — so a description is all we have to go on.</p>"),
    ])
    yield "privacy-policy.html", prose_page("privacy-policy.html", f"Privacy Policy | {n}", f"{n} privacy policy: your images are never uploaded; how ads and cookies work.", "Privacy Policy", [
        ("Your images", f"<p>{n}'s tools process images entirely within your web browser. Files you drop into a tool are never uploaded to our servers and are never seen by us — all processing happens locally on your device using your browser's built-in capabilities.</p>"),
        ("Information we collect", "<p>We do not require an account and do not collect personal information to use the tools. Like most websites, our hosting provider may log basic technical information such as IP address, browser type and pages visited, for security and diagnostic purposes." + (" We use Google Analytics to understand which tools are used most; it sets cookies and collects anonymised usage data — see Google's privacy policy for details." if ANALYTICS["ga4"] else "") + "</p>"),
        ("Advertising", "<p>This site displays ads served by Google AdSense. Google and its partners may use cookies to serve ads based on your prior visits to this or other websites. You can opt out of personalised advertising at <a href='https://adssettings.google.com' target='_blank' rel='noopener'>Google Ads Settings</a>. Where the law requires it (for example in the European Economic Area, the UK and Switzerland), visitors are asked for consent through Google's consent message before advertising cookies are used. You can also learn how Google uses data from sites that use its services at <a href='https://policies.google.com/technologies/partner-sites' target='_blank' rel='noopener'>policies.google.com/technologies/partner-sites</a>. Your images are never part of any of this: they stay on your device and are not shared with advertisers or anyone else.</p>"),
        ("Cookies", "<p>We set one item in your browser's local storage to remember your light/dark theme choice. All other cookies are set by third-party services (advertising, analytics) as described above.</p>"),
        ("Contact", f"<p>Questions about this policy: <a href='mailto:{e}'>{e}</a>.</p><p><em>Last updated: {datetime.date.today():%d %B %Y}</em></p>"),
    ])
    yield "terms.html", prose_page("terms.html", f"Terms of Use | {n}", f"Terms of use for {n}'s free browser-based image tools.", "Terms of Use", [
        ("Use of the tools", f"<p>{n} is provided free of charge for personal and commercial use. You may process any images you have the right to use. Because processing happens on your device, you retain full ownership and responsibility for your files and their content.</p>"),
        ("No warranty", "<p>The tools are provided 'as is'. We test them carefully, but we can't guarantee they are error-free or suitable for every purpose. Always keep your original files — the tools never modify them, but you should check results before deleting anything.</p>"),
        ("Changes", "<p>We may update, add or remove tools at any time. These terms may change; continued use after a change means you accept the updated terms.</p>"),
        ("Contact", f"<p><a href='mailto:{e}'>{e}</a></p>"),
    ])
    yield author_path(), author_page()
    yield "404.html", prose_page("404.html", f"Page not found | {n}", "That page doesn't exist.", "Page not found", [
        ("Sorry — that page isn't here", "<p>The link may be out of date. Head back to the <a href='index.html'>full list of tools</a>, or try one of the popular ones: <a href='png-to-jpg.html'>PNG to JPG</a>, <a href='compress-jpg.html'>Compress JPG</a>, <a href='jpg-to-pdf.html'>JPG to PDF</a>.</p>"),
    ], noindex=True)

# =====================================================================
# 6. .htaccess for Apache/LiteSpeed hosts (Hostinger, cPanel, etc.)
#    Netlify/Vercel ignore this file — harmless to ship everywhere.
# =====================================================================
HTACCESS = """# --- PixelShrink (generated by build.py) ---
Options -Indexes
ErrorDocument 404 /404.html

<IfModule mod_rewrite.c>
RewriteEngine On

# Force HTTPS
RewriteCond %{HTTPS} !=on
RewriteRule ^ https://%{HTTP_HOST}%{REQUEST_URI} [L,R=301]

# Redirect www -> non-www (delete these 2 lines if you prefer www)
RewriteCond %{HTTP_HOST} ^www\\.(.+)$ [NC]
RewriteRule ^ https://%1%{REQUEST_URI} [L,R=301]

# /blog/index.html -> /blog/   and  /index.html -> /
RewriteCond %{THE_REQUEST} \\s/([^\\s?]*)index\\.html[\\s?] [NC]
RewriteRule ^ /%1 [R=301,L]

# /png-to-jpg.html  ->  /png-to-jpg   (permanent, keeps old links working)
RewriteCond %{THE_REQUEST} \\s/([^\\s?]+)\\.html[\\s?] [NC]
RewriteRule ^ /%1 [R=301,L]

# /png-to-jpg  ->  serve png-to-jpg.html
RewriteCond %{REQUEST_FILENAME} !-d
RewriteCond %{REQUEST_FILENAME}.html -f
RewriteRule ^([^.]+)$ $1.html [L]
</IfModule>

# Compression
<IfModule mod_deflate.c>
AddOutputFilterByType DEFLATE text/html text/css text/plain text/xml application/javascript application/json image/svg+xml
</IfModule>

# WebAssembly + module scripts for the WebP encoder (needs the right MIME types)
<IfModule mod_mime.c>
AddType application/wasm .wasm
AddType text/javascript .js
</IfModule>

# Browser caching (pages short, so updates show quickly; assets long)
<IfModule mod_expires.c>
ExpiresActive On
ExpiresByType text/html "access plus 1 hour"
ExpiresByType text/xml "access plus 1 day"
ExpiresByType image/svg+xml "access plus 1 month"
</IfModule>

# Security headers
<IfModule mod_headers.c>
Header set X-Content-Type-Options "nosniff"
Header set Referrer-Policy "strict-origin-when-cross-origin"
Header set X-Frame-Options "SAMEORIGIN"
</IfModule>
"""

def logo_raster(size):
    """Logo as an RGBA Pillow image at `size` px, or None. PNG logos are resized; SVG logos are
    rasterised with cairosvg if installed, otherwise via a headless Chromium (playwright) if installed."""
    f = SITE.get("logo_file")
    if not f or not (ROOT / f).exists(): return None
    from PIL import Image
    path = ROOT / f
    if path.suffix.lower() != ".svg":
        return Image.open(path).convert("RGBA").resize((size, size), Image.LANCZOS)
    try:
        import cairosvg, io
        return Image.open(io.BytesIO(cairosvg.svg2png(url=str(path), output_width=size, output_height=size))).convert("RGBA")
    except Exception: pass
    try:
        from playwright.sync_api import sync_playwright
        import io
        with sync_playwright() as p:
            b = p.chromium.launch(); pg = b.new_page(viewport={"width": size, "height": size}, device_scale_factor=1)
            pg.set_content(f'<body style="margin:0;background:transparent"><img src="{logo_data_uri()}" style="width:{size}px;height:{size}px;display:block"></body>')
            png = pg.screenshot(omit_background=True); b.close()
        return Image.open(io.BytesIO(png)).convert("RGBA")
    except Exception: return None

def make_og_image():
    """1200×630 social-share image. Uses Pillow if installed; otherwise skips with a note."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print("note: Pillow not installed — og-image.png not generated (pip install pillow). Social previews will lack an image.")
        return
    W, H = 1200, 630
    img = Image.new("RGB", (W, H), (15, 17, 23))
    d = ImageDraw.Draw(img)
    for x in range(W):  # gradient band
        t = x / W; d.line([(x, 0), (x, 14)], fill=(int(99 + (139 - 99) * t), int(102 + (92 - 102) * t), int(241 + (246 - 241) * t)))
    def font(size, bold=True):
        for f in (["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"] if bold else ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]) + ["arialbd.ttf", "arial.ttf", "/System/Library/Fonts/Helvetica.ttc"]:
            try: return ImageFont.truetype(f, size)
            except Exception: pass
        return ImageFont.load_default()
    a, b = SITE.get("logo") or (SITE["name"], "")
    icon = logo_raster(160)
    if icon is not None:
        img.paste(icon, (80, 60), icon)
        # apple touch icon (180px) for iOS home-screen bookmarks
        logo_raster(180).save(DIST / "apple-touch-icon.png")
    else:
        d.rounded_rectangle((80, 100, 160, 180), radius=20, fill=(99, 102, 241))
        d.text((120, 140), (a or SITE["name"])[:1], font=font(48), fill="white", anchor="mm")
    tx = 270 if icon is not None else 190
    f1 = font(84); d.text((tx, 140), a, font=f1, fill="white", anchor="lm")
    d.text((tx + d.textlength(a, font=f1), 140), b, font=f1, fill=(139, 140, 248), anchor="lm")
    d.text((80, 300), SITE["tagline"], font=font(44, False), fill=(226, 228, 236))
    d.text((80, 380), f"{len(TOOLS)} tools · Convert · Compress · Resize · PDF · No upload", font=font(30, False), fill=(146, 152, 172))
    d.text((80, 540), SITE["domain"].replace("https://", "").replace("http://", ""), font=font(30, False), fill=(146, 152, 172))
    img.save(DIST / "og-image.png", optimize=True)

# =====================================================================
# 7. BUILD
# =====================================================================
# =====================================================================
# 6b. BLOG
# =====================================================================
def _tool_card_inline(slug, label=None):
    t = TOOLS.get(slug)
    if not t:
        return ""
    return (f'<a class="tool-cta" href="{slug}.html"><div class="ico">{tool_icon(t)}</div>'
            f'<div><b>{esc(label or t["card"])}</b><span>{esc(t["card_desc"])} — free, no upload</span></div>'
            f'<span class="go">{ICON["arrow"]}</span></a>')

def _fmt_date(d):
    try: return datetime.date.fromisoformat(d).strftime("%d %B %Y")
    except Exception: return d

def article_page(a, all_articles):
    body_html, toc = blogmod.render_markdown(a["body"], _tool_card_inline)
    toc_html = ""
    if len(toc) >= 3:
        items = "".join(f'<li><a href="#{i}">{esc(t)}</a></li>' for i, t in toc)
        toc_html = f'<nav class="toc" aria-label="On this page"><b>On this page</b><ul>{items}</ul></nav>'
    tools_html = ""
    if a["tools"]:
        cards = "".join(_tool_card_inline(sl) for sl in a["tools"] if sl in TOOLS)
        if cards: tools_html = f'<section class="section"><h2>Tools mentioned in this article</h2><div class="tool-ctas">{cards}</div></section>'
    others = [x for x in all_articles if x["slug"] != a["slug"]]
    more = ""
    if others:
        cards = "".join(post_card(o) for o in others)
        more = f'<section class="section"><h2>More from the blog</h2><div class="post-grid">{cards}</div></section>'
    updated = f' · Updated {_fmt_date(a["updated"])}' if a["updated"] else ""
    body = f'''<main><div class="layout{'' if ad("side") else ' single'}"><div>
  {breadcrumb([("Home", "index.html"), ("Blog", "blog/index.html"), (a["h1"], None)])}
  <article class="post">
    <div class="eyebrow">Guide</div>
    <h1>{esc(a["h1"])}</h1>
    <div class="post-meta">{_fmt_date(a["date"])}{updated} · {a["minutes"]} min read · by <a rel="author" href="{author_path()}">{esc(SITE["author"]["name"])}</a></div>
    <figure class="post-cover"><img src="{cover_url(a)}" width="1200" height="630" alt="Cover image for: {esc(a["h1"])}" fetchpriority="high" decoding="async"></figure>
    {ad("top")}
    {toc_html}
    <div class="prose-body">{body_html}</div>
    {author_box()}
  </article>
  {tools_html}
  {ad("mid", "rect")}
  {more}
  {ad("bottom")}
</div>
{('<aside class="sidebar"><div class="sticky">' + ad("side", "tall") + '</div></aside>') if ad("side") else ''}
</div></main>'''
    url = f'{SITE["domain"]}/blog/{a["slug"]}.html'
    author = (SITE.get("designer") or {}).get("name", SITE["name"])
    jsonld = [
        {"@context": "https://schema.org", "@type": "Article", "headline": a["h1"], "description": a["description"],
         "datePublished": a["date"], "dateModified": a["updated"] or a["date"],
         "author": author_person_ld(),
         "publisher": {"@type": "Organization", "name": SITE["name"], "logo": {"@type": "ImageObject", "url": SITE["domain"] + "/og-image.png"}},
         "mainEntityOfPage": {"@type": "WebPage", "@id": url}, "image": SITE["domain"] + cover_url(a),
         "wordCount": a["words"], "inLanguage": "en"},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE["domain"] + "/"},
            {"@type": "ListItem", "position": 2, "name": "Blog", "item": f'{SITE["domain"]}/blog/'},
            {"@type": "ListItem", "position": 3, "name": a["h1"], "item": url}]},
    ]
    return page_shell(title=a["title"], meta=a["description"], path=f'blog/{a["slug"]}.html', body=body, jsonld=jsonld, og_image=cover_url(a))

def blog_index(articles):
    cards = "".join(post_card(a, lg=True, show_date=True) for a in articles)
    body = f'''<main><div class="container" style="max-width:900px">
  {breadcrumb([("Home", "index.html"), ("Blog", None)])}
  <div class="eyebrow">Blog</div>
  <h1>Guides to image formats, compression and the web</h1>
  <p class="lead">Practical, jargon-light explanations from the person who built the tools — what the formats actually do, which one to use, and how to make your images smaller without wrecking them.</p>
  {ad("top")}
  <h2 class="sr-head">Latest articles</h2>
  <div class="post-grid">{cards}</div>
  {ad("bottom")}
</div></main>'''
    jsonld = [{"@context": "https://schema.org", "@type": "Blog", "name": f'{SITE["name"]} Blog', "url": f'{SITE["domain"]}/blog/',
               "blogPost": [{"@type": "BlogPosting", "headline": a["h1"], "url": f'{SITE["domain"]}/blog/{a["slug"]}.html',
                             "datePublished": a["date"], "description": a["description"]} for a in articles]}]
    return page_shell(title=f'Blog — Image Format Guides & Tips | {SITE["name"]}',
                      meta="Guides on image formats, compression, favicons and web performance — from the developer behind ConvertPicto's free browser-based image tools.",
                      path="blog/index.html", body=body, jsonld=jsonld, current="blog/index.html")

def build():
    if DIST.exists(): shutil.rmtree(DIST)
    DIST.mkdir()
    pages = []
    (DIST / "index.html").write_text(home_page(), encoding="utf-8"); pages.append(("index.html", "1.0", "weekly"))
    for t in TOOLS.values():
        (DIST / f'{t["slug"]}.html').write_text(tool_page(t), encoding="utf-8"); pages.append((f'{t["slug"]}.html', "0.8", "monthly"))
    articles = blogmod.load_articles(ROOT)
    if articles:
        (DIST / "blog").mkdir(exist_ok=True)
        (DIST / "blog" / "index.html").write_text(blog_index(articles), encoding="utf-8"); pages.append(("blog/index.html", "0.7", "weekly"))
        for a in articles:
            (DIST / "blog" / f'{a["slug"]}.html').write_text(article_page(a, articles), encoding="utf-8")
            pages.append((f'blog/{a["slug"]}.html', "0.7", "monthly"))
    for name, content in static_pages():
        (DIST / name).parent.mkdir(parents=True, exist_ok=True)
        (DIST / name).write_text(content, encoding="utf-8")
        if name.startswith("author/"): pages.append((name, "0.5", "monthly"))
        elif name != "404.html": pages.append((name, "0.3", "yearly"))
    today = datetime.date.today().isoformat()
    urls = "".join(f'<url><loc>{SITE["domain"] + "/" if p == "index.html" else SITE["domain"] + "/" + p}</loc><lastmod>{today}</lastmod><changefreq>{c}</changefreq><priority>{pr}</priority></url>' for p, pr, c in pages)
    (DIST / "sitemap.xml").write_text(clean(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>'), encoding="utf-8")
    (DIST / ".htaccess").write_text(HTACCESS, encoding="utf-8")
    if (SRC / "vendor").exists(): shutil.copytree(SRC / "vendor", DIST / "vendor")
    make_og_image()
    try:
        _logo = logo_raster(44)
        for a in articles: covermod.make_cover(a["slug"], a["title"], DIST / "blog" / "img", brand=SITE["name"], logo=_logo)
    except ImportError:
        print("note: Pillow not installed — blog cover images not generated.")
    if (ADS["enabled"] or ADS.get("verify")) and ads_client_real():
        (DIST / "ads.txt").write_text(f"google.com, {ADS['client'].replace('ca-', '', 1)}, DIRECT, f08c47fec0942fa0\n", encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE['domain']}/sitemap.xml\n", encoding="utf-8")
    print(f"built {len(pages) + 1} pages into {DIST}/  ({len(TOOLS)} tools, {len(articles)} articles)")

if __name__ == "__main__":
    build()
