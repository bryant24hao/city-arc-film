#!/usr/bin/env node
// Copyright (C) 2026 bryant24hao and contributors
// SPDX-License-Identifier: AGPL-3.0-only
// Reproject one nearly symmetric convex horizon. Input coordinates use the crop's top left.
import fs from 'node:fs';
import { resolve } from 'node:path';
import { parseArgs } from 'node:util';
import { execFileSync } from 'node:child_process';

const usage = 'node align.mjs INPUT OUTPUT.png --apex Y --edge Y [--sky Y] [--crop X,Y,W,H] [--width 1280]';
const check = (ok, why) => { if (!ok) throw Error(why); };
const decimal = s => /^\d+(\.\d+)?$/.test(s) ? Number(s) : NaN;
const clamp = (x, hi) => Math.max(0, Math.min(hi, x));

function run() {
  const options = Object.fromEntries(['apex', 'edge', 'sky', 'crop', 'width'].map(k => [k, { type:'string' }]));
  const {positionals, values:v} = parseArgs({options, allowPositionals:true});
  check(positionals.length === 2, usage);
  const [src, dest] = positionals.map(p => resolve(p));
  check(/\.(png|webp|jpe?g)$/i.test(src) && fs.statSync(src).isFile(), 'Expected a local PNG, JPEG or WebP still.');
  check(/\.png$/i.test(dest) && !fs.existsSync(dest), 'Choose an unused output path ending in .png.');
  const W = decimal(v.width ?? '1280'), H = W * 9/16;
  check(W >= 16 && W <= 7680 && W % 16 === 0, 'Width must be a multiple of 16 from 16 to 7680.');
  const input = ['-v','error','-protocol_whitelist','file','-f','image2','-pattern_type','none','-i',src];
  const dim = execFileSync('ffprobe', [...input,'-show_entries','stream=width,height','-of','csv=p=0']);
  const [iw,ih] = String(dim).trim().split(',').map(Number);
  const crop = v.crop === undefined ? [0,0,iw,ih] : v.crop.split(',').map(decimal);
  const [x0,y0,w,h] = crop;
  check(crop.length===4 && crop.every(Number.isSafeInteger) && w>1 && h>1 && x0+w<=iw && y0+h<=ih,
        'Crop must be X,Y,W,H inside the source.');
  const top = decimal(v.apex), edge = decimal(v.edge);
  const sky = v.sky === undefined ? Math.max(1,top-h*.025) : decimal(v.sky);
  check(sky>0 && sky<=top && top<=edge && edge<h-1, 'Require 0 < sky <= apex <= edge < crop height - 1.');
  const io = {maxBuffer:256*1024*1024};
  check(w*h*3 < io.maxBuffer, 'Crop too large.');
  const raw = execFileSync('ffmpeg', ['-nostdin','-noautorotate', ...input, '-vf', `format=rgb24,crop=${w}:${h}:${x0}:${y0}`,
    '-frames:v','1','-f','rawvideo','pipe:1'], io);
  check(raw.length === w*h*3, 'Incomplete source frame.');
  const dst = Buffer.alloc(W*H*3);

  // Circle through (0,438), (640,349), (1280,438) in design space.
  const radius = (640**2+89**2)/(2*89);
  for (let x=0; x<W; x++) {
    const u = (x+.5)*2/W-1;
    const crest = (349+radius-Math.sqrt(radius**2-(640*u)**2))*H/720;
    const bend = (edge-top)*u*u*(.96+.04*u*u);
    const floor = top+bend, ceiling = sky+bend*.67;
    const sx = clamp((x+.5)*w/W-.5,w-1), ix = Math.min(w-2,Math.floor(sx)), a = sx-ix;
    // Resample the two sides separately. Keep the upper window clear of the old silhouette.
    function sample(sy,c) {
      const py = clamp(sy-.5,h-1), iy = Math.min(h-2,Math.floor(py)), b = py-iy;
      const i = 3*(iy*w+ix)+c, j = i+3*w;
      return (1-b)*(raw[i]*(1-a)+raw[i+3]*a) + b*(raw[j]*(1-a)+raw[j+3]*a);
    }
    for (let y=0; y<H; y++) {
      const alpha = clamp(y+1-crest,1);
      const up = Math.min(crest,y+.5)*ceiling/crest;
      const down = floor+Math.max(0,y+.5-crest)*(h-floor)/(H-crest);
      for (let c=0; c<3; c++) {
        const color = alpha===1 ? sample(down,c) : alpha===0 ? sample(up,c)
          : sample(down,c)*alpha+sample(up,c)*(1-alpha);
        dst[(y*W+x)*3+c] = Math.round(color);
      }
    }
  }
  const png = execFileSync('ffmpeg', ['-v','error','-f','rawvideo','-pix_fmt','rgb24',
    '-video_size',W+'x'+H,'-i','pipe:0','-frames:v','1','-c:v','png','-f','image2pipe','pipe:1'], {...io,input:dst});
  fs.writeFileSync(dest,png,{flag:'wx'});
  console.log(JSON.stringify({width:W,height:H,apex:349*H/720,edge:438*H/720,output:dest}));
}
try {
  if (process.argv.includes('--help')) console.log(usage);
  else run();
} catch (error) {
  console.error(error.stderr?.toString().trim() || error.message);
  process.exitCode = 1;
}
