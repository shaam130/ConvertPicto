---
title: How to Convert PNG to JPG (and What You Lose): Measured on 6 Image Types
h1: How to convert PNG to JPG, and what happens to size, quality and transparency
description: Convert PNG to JPG free on any device. We measured six image types: photos got 88% smaller, but charts and logos got bigger. Plus what happens to transparency.
excerpt: Converting PNG to JPG makes photos far smaller and makes charts and logos bigger. How to do it on any device, the measured sizes, and when to keep the PNG.
date: 2026-11-22
keyword: how to convert png to jpg
tools: png-to-jpg, compress-jpg, png-to-webp, compress-png
---

**The short answer:** drop the PNG into a converter, pick a quality around 85%, and save. For photos that is a big win: our five test photos went from 2,997 KB as PNG to 364 KB as JPG, 88% smaller. For charts, logos and text it is the wrong move. JPG made our chart **117% bigger** and our logo **35% bigger**, and transparent areas become a solid colour. The measurements are below, so you can see which kind of image you have.

## How to convert PNG to JPG

**In your browser, on any device.** Open the [PNG to JPG converter](/png-to-jpg) and drop your files in. Leave the quality at 85%, or move the slider up for a little more detail. If the PNG has a transparent background, pick the colour it should become (white by default). Then download each file, or all of them as a ZIP. The conversion runs on your own device, so nothing is uploaded, and it works the same in a phone browser.

**On Windows.** Open the PNG in Paint, choose File, then Save as, then JPEG picture. Paint does not let you choose the quality.

**On a Mac.** Open the PNG in Preview, choose File, then Export, set Format to JPEG, and use the Quality slider before you save.

## What we measured

We took six PNGs: five photographs, two website screenshots, a text-heavy page, a bar chart, and a logo with a transparent background and a soft shadow. Each went through ConvertPicto's PNG to JPG converter in headless Chromium at 85% (the default), 92% and 100% quality. To score quality we compared each JPG with the original as it looks on a white background, using SSIM, where 1.000 means identical.

| Image | PNG | JPG 85% | JPG 92% | JPG 100% |
|---|---|---|---|---|
| Photos (5, combined) | 2,997 KB | 364 KB (88% smaller) | 541 KB (82% smaller) | 1,860 KB (38% smaller) |
| Home-page screenshot | 292 KB | 115 KB (61% smaller) | 147 KB (50% smaller) | 476 KB (63% larger) |
| Tool-page screenshot | 124 KB | 77 KB (38% smaller) | 97 KB (22% smaller) | 309 KB (149% larger) |
| Text-heavy page | 234 KB | 199 KB (15% smaller) | 248 KB (6% larger) | 653 KB (179% larger) |
| Bar chart | 21 KB | 47 KB (117% larger) | 54 KB (152% larger) | 101 KB (372% larger) |
| Transparent logo | 13 KB | 17 KB (35% larger) | 22 KB (69% larger) | 57 KB (349% larger) |

And the quality scores for the same files:

| Image | JPG 85% | JPG 92% | JPG 100% |
|---|---|---|---|
| Photos (average of 5) | 0.927 | 0.949 | 0.998 |
| Home-page screenshot | 0.982 | 0.987 | 0.999 |
| Tool-page screenshot | 0.989 | 0.993 | 0.999 |
| Text-heavy page | 0.977 | 0.984 | 1.000 |
| Bar chart | 0.976 | 0.980 | 1.000 |
| Transparent logo | 0.981 | 0.985 | 1.000 |

## What the numbers say

**Photos are what JPG is for.** At 85% the five photos shrank by 88%. The lowest quality score came from a detailed space photo full of tiny stars, the hardest kind of picture for JPG. If a photo has a lot of fine detail, 92% is a safer choice, and it was still 82% smaller than the PNG.

**100% quality is a trap.** It produced a file larger than the PNG for five of the six images, and even the photos were only 38% smaller. JPG at 100% is still lossy, so you get a bigger file without getting an exact copy. Stay between 85% and 92%.

**Charts and logos get bigger.** JPG is designed for the smooth, gradual changes in a photo. Flat colour and sharp edges are exactly what PNG stores efficiently, and JPG has to spend extra data on the ripples it creates around each edge. Our chart more than doubled in size at 85%.

**Text-heavy images gain little.** The text page was only 15% smaller at 85% and slightly larger at 92%. Small text also picks up faint smudges around the letters. Keep these as PNG, or try WebP.

## What happens to transparency

JPG cannot store transparency. When you convert, every transparent pixel is filled with a solid colour. In our test the logo's transparent background came out pure white, which is the default, and the soft shadow was blended into the white. You can pick a different background colour in the converter before you convert, for example to match the page the image will sit on. If you need the background to stay transparent, keep the PNG or use WebP, which supports transparency and is usually much smaller. Our [WebP vs PNG measurements](/blog/webp-vs-png) cover that.

## Should you convert it?

| Your image | Convert to JPG? | Why |
|---|---|---|
| A photo saved as PNG | Yes, at 85% to 92% | 82% to 88% smaller in our test |
| A screenshot to email or upload | Usually, at 85% | 38% to 61% smaller in our test |
| A page of text or a document scan | Probably not | Only 15% smaller, and text gets slightly soft |
| A chart, logo or icon | No | It got bigger: 117% for the chart, 35% for the logo |
| Anything that needs a transparent background | No | JPG fills it with a solid colour |
| A form that only accepts JPG | Yes, at 92% | Then [compress it](/compress-jpg) if the form has a size limit |

If the image is for a website rather than a form or an email, WebP is often the better target than JPG: it handles photos and graphics, and supports transparency. Our comparison of [PNG, JPG and WebP on five image types](/blog/png-vs-jpg-vs-webp-tested) has the numbers.

## Limits of this test

Six images are a sample, not a survey, and your percentages will differ. Other converters use other JPG encoders and may give somewhat different sizes at the same quality number. We scored quality with SSIM, which tracks visible differences well but is not the same as looking at the picture yourself, so check anything important at full size before you delete the original.

:::tool png-to-jpg|Convert PNG to JPG:::
:::tool compress-jpg|Compress a JPG:::
:::tool png-to-webp|Convert PNG to WebP:::
