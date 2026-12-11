---
title: Does Converting JPG to PNG Improve Quality? We Tested It
h1: Does converting JPG to PNG improve quality? What we measured
description: Converting JPG to PNG keeps every pixel but does not bring back lost detail, and our files got 5 times bigger. When it is still worth doing, with measured results.
excerpt: Converting a JPG to PNG cannot restore detail, and the file gets about five times bigger. It does protect a photo you are going to edit and save several times.
date: 2026-11-22
keyword: convert jpg to png
tools: jpg-to-png, png-to-jpg, compress-jpg, crop-image
---

**The short answer:** no. Converting a JPG to PNG keeps the picture exactly as it is: our five test photos came out pixel for pixel identical. But it cannot bring back detail the JPG already threw away, and the files got about **five times bigger**, from 715 KB to 3,623 KB in total. Converting is still worth it in a few cases, mainly when you are going to edit a photo and save it several times.

## What we tested

We took five JPG photographs and converted each with ConvertPicto's [JPG to PNG converter](/jpg-to-png) in headless Chromium. Then we compared every pixel of the PNG with the JPG as it decodes.

| Photo | JPG | PNG | Size change | Pixels changed |
|---|---|---|---|---|
| Astronaut | 97 KB | 489 KB | 5.0 times bigger | None |
| Cat | 49 KB | 261 KB | 5.3 times bigger | None |
| Coffee | 102 KB | 535 KB | 5.2 times bigger | None |
| Rocket | 72 KB | 407 KB | 5.6 times bigger | None |
| Space photo | 395 KB | 1,930 KB | 4.9 times bigger | None |
| **Total** | **715 KB** | **3,623 KB** | **5.1 times bigger** | **None** |

The browser saves these PNGs without extra compression. A PNG optimiser would shave a little off, but when we optimised PNG photos in an earlier test the saving was small, so the PNG would still be several times the size of the JPG.

## Why it cannot add quality

JPG makes files small by throwing away fine detail when the file is saved. That detail is gone. PNG is lossless, so it stores exactly what it is given, and what it is given is the JPG after the detail was lost, blocky edges and all. It is like scanning a photocopy on a better scanner: you get a faithful copy of the photocopy.

## When converting is worth it

**1. You will edit and save the photo several times.** This is the real reason to convert, and we measured it. These re-save tests used a standard JPEG encoder (libjpeg, through the Pillow library) at 85% quality, not our website, and scored the result with PSNR, where higher is better and a drop of about 3 dB means roughly twice as much error.

| What happens between saves | After 1 save | After 5 saves | After 10 saves |
|---|---|---|---|
| Nothing, re-saved as JPG at the same setting | 34.6 dB | 34.3 dB | 34.3 dB |
| A small 3-pixel crop, then saved as JPG | 34.6 dB | 31.4 dB | 29.8 dB |
| Saved as PNG | No change | No change | No change |

The first row surprised us. Opening a JPG and saving it again at the same setting barely made it worse, because almost all of the damage happens on the first save. Real editing is different. A crop of just 3 pixels moves the grid of 8×8 blocks that JPG works in, so each save damages the picture again. After 10 rounds the error was about three times what it was after the first save. Saved as PNG between edits, the picture did not change at all. So convert to PNG while you are editing, and save the final version once, in whatever format you need.

**2. A site or app only accepts PNG.** Then convert, and expect the larger file.

**3. You are going to add transparency.** PNG can store a transparent background and JPG cannot. Converting alone does not remove the background, though. The white or coloured background in your JPG stays solid. You need an editor to cut it out after converting.

## When not to convert

Do not convert a photo you are going to share, email or upload to a form with a size limit. It will be about five times bigger and look exactly the same. If your real problem is a JPG that is too large, [compress it](/compress-jpg) instead. If it needs a particular shape or size, [crop it](/crop-image) and save it as JPG once.

If you have a screenshot, logo or chart that was saved as JPG by mistake, converting it to PNG will not remove the smudges around the edges. Take a fresh screenshot or export it again from the original, this time as PNG.

## How to convert JPG to PNG

**In your browser, on any device.** Open the [JPG to PNG converter](/jpg-to-png), drop in one or more JPGs, and download the PNGs, one by one or as a ZIP. Nothing is uploaded.

**On Windows.** Open the JPG in Paint, choose File, then Save as, then PNG picture.

**On a Mac.** Open the JPG in Preview, choose File, then Export, and set Format to PNG.

## Limits of this test

Five photos are a small sample, and other images will give different size ratios. Graphics with large flat areas usually grow less than photos when converted to PNG. The re-save test used one encoder and one quality setting. Other editors may round colours differently, so treat the numbers as a guide to the pattern rather than exact figures.

:::tool jpg-to-png|Convert JPG to PNG:::
:::tool compress-jpg|Compress a JPG:::
:::tool crop-image|Crop an image:::
