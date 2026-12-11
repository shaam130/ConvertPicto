---
title: Passport Photo Size in Pixels: 35×45 mm at 72, 150, 300 and 600 DPI
h1: Passport photo size in pixels, cm and inches, at every DPI
description: How many pixels is a 35×45 mm passport photo? 413×531 at 300 DPI, but 132×170 at 96 DPI and 827×1063 at 600 DPI. A table for 35×45, 2×2 inch, 50×70, 33×48 and 40×60 mm photos, and why DPI changes the answer.
excerpt: Passport photo size in pixels depends on the DPI you choose. One table for five common sizes at 72, 96, 150, 300 and 600 DPI, the formula behind it, and how to pick the right row for a form or a print shop.
date: 2026-12-11
keyword: passport size photo in pixels
tools: passport-photo-maker, us-passport-photo, india-passport-photo, resize-image
---

**The short answer.** A 35×45 mm passport photo is **413×531 pixels at 300 DPI**, the usual print resolution. The same photo is 132×170 pixels at 96 DPI, 207×266 at 150 DPI and 827×1063 at 600 DPI. A passport size in centimetres is 3.5×4.5 cm, and in inches 1.38×1.77.

The pixel count changes because a pixel has no fixed size. Millimetres only become pixels once you pick a DPI (dots per inch). Forms often skip that step and quote pixels alone, which is why one site says 413×531 and another says 354×472 for what looks like the same photo.

## The formula

Pixels = millimetres ÷ 25.4 × DPI. For 35 mm at 300 DPI: 35 ÷ 25.4 × 300 = 413. For 45 mm: 531. Round to the nearest whole pixel. Every number in this page comes from that formula.

## Passport photo sizes in pixels, at five resolutions

| Photo | Size in cm | Size in inches | 72 DPI | 96 DPI | 150 DPI | 300 DPI | 600 DPI |
|---|---|---|---|---|---|---|---|
| 35×45 mm (UK, EU, Pakistan, Japan, Australia) | 3.5×4.5 | 1.38×1.77 | 99×128 | 132×170 | 207×266 | 413×531 | 827×1063 |
| 2×2 inch (USA) | 5.1×5.1 | 2×2 | 144×144 | 192×192 | 300×300 | 600×600 | 1200×1200 |
| 50×70 mm (Canada) | 5×7 | 1.97×2.76 | 142×198 | 189×265 | 295×413 | 591×827 | 1181×1654 |
| 33×48 mm (China, print) | 3.3×4.8 | 1.30×1.89 | 94×136 | 125×181 | 195×283 | 390×567 | 780×1134 |
| 40×60 mm (Saudi Arabia, Vietnam visa) | 4×6 | 1.57×2.36 | 113×170 | 151×227 | 236×354 | 472×709 | 945×1417 |

The US row uses 2 inches exactly, which is why it shows 600×600 and not the 602×602 you get from 51 mm. The 35×45 mm row for Pakistan, the UK and the rest comes from the [passport photo size guide](/blog/passport-photo-size-guide), where we list the sources.

:::tool passport-photo-maker|Crop to a passport photo size:::

## Which DPI should you pick?

**For printing, 300 DPI.** Photo shops and home printers print at about 300 DPI, so a 413×531 file fills a 35×45 mm print sharply. At 150 DPI the print gets soft.

**For an upload form, follow the form.** A form that gives pixels (for example 630×810 for Indian passports or 600×600 for US visas) is not asking for a DPI at all, so use those pixels exactly. Our tools for those are the [India passport photo tool](/india-passport-photo) and the [US passport photo tool](/us-passport-photo).

**For a screen only, 72 or 96 DPI does not help.** Browsers ignore DPI when showing an image. A 413×531 photo looks the same on a screen whether it is tagged 72 or 300 DPI. What matters is the pixel count and the file size.

**600 DPI is for scanners and fussy print requirements.** It doubles the pixels in each direction, so the photo has four times as many pixels and the file gets much bigger. Use it only if a mission or printer asks for it.

## Why different sites quote different pixels for the same photo

Because they choose different DPIs. 413×531 is 35×45 mm at 300 DPI. 827×1063 is the same photo at 600 DPI. 354×472 is a different thing: it is the pixel size the Chinese visa centres ask for in their online form, and it is not a conversion of any print size. And 630×810 is the Indian passport upload size, which has the same shape as 35×45 mm but more pixels. When a form states pixels, use them as they are.

## Pixels and file size are two different limits

Many forms limit the file size in kilobytes as well as the pixels, and the two interact. A 413×531 photo is about 220,000 pixels. The same photo saved as a JPG can be several times larger at high quality than at low quality, and the pixel size does not change. The Pakistani e-Services page, for example, states a 20 KB limit and a 35×45 mm size but no pixel size, while the Indian notices state pixels and a 250 KB limit. When a form gives a size in KB, the quality setting (or a smaller pixel size) is what you change, not the DPI. See [how to compress an image to a specific size in KB](/blog/compress-image-to-specific-size-kb) and the [Pakistan passport photo size guide](/blog/pakistan-passport-photo-size).

## Convert millimetres to pixels for any size

If your size is not in the table, use the formula, or pick **Custom** in the [photo tool](/passport-photo-maker) and enter millimetres. At 300 DPI the tool does the conversion and saves the exact pixel size.

## Common questions

**What is passport size in pixels?** 413×531 for the 35×45 mm photo at 300 DPI.

**What is passport size in cm?** 3.5×4.5 cm.

**What is passport size in inches?** 1.38×1.77 inches. The US photo is a different shape, 2×2 inches.

**Is a bigger pixel size better?** Not for a form with a limit. Above the size the form asks for, you only make the file bigger. For printing, 300 DPI is enough.

**Why does my photo look blurry after resizing?** Making a small photo bigger cannot add detail. Start from the original photo and crop it down, instead of enlarging a small copy.
