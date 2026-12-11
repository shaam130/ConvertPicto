---
title: How to Check That an Image Converter Does Not Upload Your Photos
h1: How to check that an image converter does not upload your photos
description: Two tests anyone can run in five minutes, the browser Network tab and an offline test, plus what we saw when we ran them on ConvertPicto, including the requests that do exist.
excerpt: You do not have to trust a "no upload" claim. Here are two checks you can run yourself in five minutes, what a real upload looks like, and what we found on our own site.
date: 2026-12-11
keyword: image converter no upload
tools: png-to-jpg, compress-jpg, passport-photo-maker, image-to-pdf
---

**The short answer:** open your browser's developer tools, switch to the Network tab, and convert a photo while watching the list. A tool that uploads your file shows a request that sends data out, usually a POST with a size close to your file's. A tool that works on your device shows nothing of the kind. You can also load the page, turn off your internet connection, and convert again. If it still works, the file cannot have gone anywhere. We ran both tests on our own site, and the results are below, including the requests that do exist.

## Why this is worth checking

Almost every online converter says "private" or "secure". Few say how you can tell. Photos can contain faces, documents, ID cards and the location where they were taken, so it is reasonable to ask. Our own page on [whether online image converters are safe](/blog/are-online-image-converters-safe) explains the risks. This page is the practical part: how to see for yourself.

## Test 1: watch the Network tab

This works in Chrome, Edge, Firefox and Safari on a computer. It takes about two minutes.

1. Open the converter page and let it finish loading.
2. Open the developer tools. On Windows or Linux press F12, or Ctrl+Shift+I. On a Mac press Cmd+Option+I (in Safari, turn on the Develop menu in Settings first).
3. Click the **Network** tab.
4. Click the clear button (a circle with a line through it) so the list is empty.
5. Drop a photo into the tool and convert it.
6. Look at the new rows.

**What an upload looks like:** a row with the method POST (or PUT), sent to a web address, whose size is about the same as your photo. If you click the row and open the **Payload** or **Request** section, you will see your file's data or its name.

**What staying on your device looks like:** no row sends your file anywhere. You may see rows that start with `blob:`. Those are the browser handing the finished file back to the page from its own memory, so you can download it. They never leave your computer.

## Test 2: turn off the internet

This test is simple and hard to fool.

1. Open the converter page and wait until it has fully loaded.
2. Turn off your Wi-Fi, or switch on airplane mode.
3. Drop a photo in and convert it.

If the file converts and downloads, the tool did not need a server to do the work, so it did not send your photo to one. Some tools fail the test in an obvious way: they hang, or show a "network error". Keep in mind that if you reload the page while offline, a page that is not saved for offline use will not open. Do the test after the page has loaded.

## What we saw on ConvertPicto

We ran both tests on the [PNG to JPG converter](/png-to-jpg) in a headless Chromium browser, using a 1.6 MB PNG photo.

| What we checked | Result |
|---|---|
| Requests while the page loaded | 7: the page itself, Google Fonts, the Google AdSense script, the Google Analytics script and three small blog thumbnails |
| Requests after we dropped the 1.6 MB file | 2, both `blob:` addresses inside the browser, with no data sent out |
| POST or PUT requests at any point | None |
| Converting again with the network switched off | Worked |

**The requests that do exist.** The page loads fonts, an ad script and an analytics script from Google. That is how a free site pays its bills, and the [privacy policy](/privacy-policy) names them. Those requests happen when the page opens. They do not include your photo, and in our test no further request left the browser when the file was converted. If you want to confirm it yourself, the two tests above are all you need.

**One more case.** Lossless WebP uses a small program that runs inside your browser (WebAssembly). The page downloads it from this site only when you ask for lossless WebP. That is a download to you, not an upload from you.

## What these tests do not prove

A clean result tells you what the page did while you watched. It cannot tell you what a different version of the page will do next month, and the Network tab only shows what your browser sends, not what a company does with data you give it later. That is why the offline test is the stronger one: a tool that works with no connection has no way to send the file. For a site you plan to trust over time, an open-source project whose code you can read is a better guarantee than a promise. The source of our converters is on [GitHub](https://github.com/shaam130/ConvertPicto).

## How to make the check a habit

You do not need to run these tests every time. Run them once for any tool that will handle passports, IDs, contracts or medical photos. If a site fails, take the photo somewhere else. For ID photos and passport pictures, our [passport photo maker](/passport-photo-maker) crops on your device, and you can use the same two tests on it.

:::tool png-to-jpg|Convert PNG to JPG, no upload:::
:::tool passport-photo-maker|Make a passport size photo:::
:::tool compress-jpg|Compress a JPG:::
