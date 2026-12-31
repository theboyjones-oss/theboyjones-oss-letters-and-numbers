"""Draws presenter concepts as SVG: warm, semi-realistic, built in layers so the eyes can blink and the mouth can move later."""
import json, sys

def shade(hexc, f):
    """lighten (f>0) or darken (f<0) a colour"""
    h = hexc.lstrip('#'); r, g, b = (int(h[i:i+2], 16) for i in (0, 2, 4))
    if f >= 0: r, g, b = (int(c + (255 - c) * f) for c in (r, g, b))
    else: r, g, b = (int(c * (1 + f)) for c in (r, g, b))
    return '#%02x%02x%02x' % (r, g, b)

CX = 150

def face_path(w, chin, jaw):
    return (f"M{CX},60 C{CX+w*.92},60 {CX+w},108 {CX+w},150 C{CX+w},{196+jaw} {CX+chin+26},{236+jaw} {CX},{250+jaw} "
            f"C{CX-chin-26},{236+jaw} {CX-w},{196+jaw} {CX-w},150 C{CX-w},108 {CX-w*.92},60 {CX},60Z")

def hair_back(p):
    w, c, st = p['w'], p['hair'], p['hairstyle']
    L, R = CX - w, CX + w
    if st == 'long':
        return f'<path d="M{L-14},110 C{L-30},40 {R+30},40 {R+14},110 C{R+30},200 {R+22},280 {R+40},330 C{R-10},350 {L+10},350 {L-40},330 C{L-22},280 {L-30},200 {L-14},110Z" fill="{c}"/>'
    if st == 'shoulder':
        return f'<path d="M{L-12},110 C{L-26},40 {R+26},40 {R+12},110 C{R+22},190 {R+16},250 {R+26},292 C{R},300 {L},300 {L-26},292 C{L-16},250 {L-22},190 {L-12},110Z" fill="{c}"/>'
    if st == 'bob':
        return f'<path d="M{L-14},110 C{L-28},40 {R+28},40 {R+14},110 C{R+20},170 {R+18},220 {R+24},258 C{R},266 {L},266 {L-24},258 C{L-18},220 {L-20},170 {L-14},110Z" fill="{c}"/>'
    if st == 'afro':
        import math
        out = []
        for i in range(26):
            a = i / 26 * 2 * math.pi
            x = CX + math.cos(a) * (w + 30); y = 128 + math.sin(a) * (w + 22) * .95
            if y > 215: continue
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{24 + (i % 3) * 4}" fill="{c}"/>')
        out.append(f'<ellipse cx="{CX}" cy="128" rx="{w+34}" ry="{w+20}" fill="{c}"/>')
        return ''.join(out)
    if st == 'bun':
        return f'<circle cx="{CX}" cy="34" r="30" fill="{c}"/><path d="M{CX-22},26 C{CX-8},14 {CX+10},14 {CX+22},28" stroke="{shade(c,.25)}" stroke-width="3" fill="none" opacity=".6"/>'
    return ''

def hair_front(p):
    w, c, st = p['w'], p['hair'], p['hairstyle']
    L, R = CX - w, CX + w
    hi = shade(c, .28); lo = shade(c, -.3)
    strands = lambda paths: ''.join(f'<path d="{d}" stroke="{hi}" stroke-width="2.2" fill="none" opacity=".55" stroke-linecap="round"/>' for d in paths)
    if st == 'sidepart':
        d = (f"M{L-3},152 C{L-10},86 {L+18},40 {CX},38 C{R-12},38 {R+10},80 {R+3},150 C{R-2},122 {R-6},104 {R-18},92 "
             f"C{CX+30},96 {CX-6},84 {CX-26},74 C{CX-44},88 {L+14},104 {L+5},152Z")
        return f'<path d="{d}" fill="{c}"/>' + strands([f"M{CX-26},74 C{CX},56 {CX+40},54 {R-14},76", f"M{CX-30},70 C{CX-50},60 {L+20},70 {L+8},110", f"M{CX-10},64 C{CX+20},50 {CX+50},52 {R-24},68"])
    if st == 'swept':
        d = (f"M{L-2},148 C{L-8},80 {L+20},30 {CX},28 C{R-20},30 {R+8},80 {R+2},148 C{R-4},118 {R-10},96 {R-24},86 "
             f"C{CX+20},78 {CX-20},78 {L+24},86 C{L+10},96 {L+4},118 {L+2},148Z")
        return f'<path d="{d}" fill="{c}"/>' + strands([f"M{L+26},84 C{CX-30},50 {CX+10},40 {R-20},60", f"M{L+30},78 C{CX-20},44 {CX+30},36 {R-14},74", f"M{CX-30},80 C{CX-10},58 {CX+30},50 {R-30},84"])
    if st == 'crop':
        d = (f"M{L},140 C{L-4},86 {L+22},48 {CX},46 C{R-22},48 {R+4},86 {R},140 C{R-4},116 {R-10},100 {R-22},94 "
             f"C{CX+26},86 {CX-26},86 {L+22},94 C{L+10},100 {L+4},116 {L},140Z")
        return f'<path d="{d}" fill="{c}" opacity=".95"/>'
    if st == 'curlyshort':
        import math
        out = [f'<path d="M{L-2},146 C{L-8},84 {L+20},42 {CX},40 C{R-20},42 {R+8},84 {R+2},146 C{R-6},118 {R-12},100 {R-26},92 C{CX+20},84 {CX-20},84 {L+26},92 C{L+12},100 {L+6},118 {L-2},146Z" fill="{c}"/>']
        for i in range(17):
            a = math.pi * (1.05 + i / 16 * .9)
            x = CX + math.cos(a) * (w + 2); y = 108 + math.sin(a) * 66
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="12" fill="{c}"/><path d="M{x-6:.1f},{y-2:.1f} a7,7 0 0 1 10,-4" stroke="{hi}" stroke-width="2" fill="none" opacity=".6"/>')
        return ''.join(out)
    if st == 'quiff':
        d = (f"M{L-2},150 C{L-8},84 {L+10},44 {CX-10},30 C{CX+30},14 {R+6},40 {R+2},150 C{R-4},120 {R-8},100 {R-20},92 "
             f"C{CX+30},74 {CX},70 {CX-20},82 C{CX-40},92 {L+12},104 {L+4},150Z")
        return f'<path d="{d}" fill="{c}"/>' + strands([f"M{CX-20},80 C{CX-14},46 {CX+20},32 {R-30},52", f"M{CX-6},76 C{CX},50 {CX+30},40 {R-20},66"])
    if st in ('long', 'shoulder'):
        d = (f"M{L-6},200 C{L-14},90 {L+16},44 {CX},42 C{R-16},44 {R+14},90 {R+6},200 C{R-2},150 {R-14},112 {CX+30},92 "
             f"C{CX+6},104 {CX-30},112 {L+18},126 C{L+8},150 {L+2},170 {L-6},200Z")
        return f'<path d="{d}" fill="{c}"/>' + strands([f"M{CX+30},92 C{CX},70 {CX-40},80 {L+14},130", f"M{CX+24},96 C{R-10},110 {R},150 {R+2},190", f"M{CX+10},70 C{CX-20},62 {L+10},80 {L+2},140"])
    if st == 'fringe':
        d = (f"M{L-6},196 C{L-14},92 {L+16},44 {CX},42 C{R-16},44 {R+14},92 {R+6},196 C{R},150 {R-6},126 {R-12},116 "
             f"C{CX+30},120 {CX-30},120 {L+12},116 C{L+6},126 {L},150 {L-6},196Z")
        return f'<path d="{d}" fill="{c}"/>' + strands([f"M{CX-40},64 L{CX-46},114", f"M{CX-10},60 L{CX-12},116", f"M{CX+24},62 L{CX+28},116"])
    if st == 'bob':
        d = (f"M{L-8},210 C{L-16},92 {L+16},44 {CX},42 C{R-16},44 {R+16},92 {R+8},210 C{R},160 {R-8},120 {CX+10},92 "
             f"C{CX-20},100 {L+20},110 {L+8},140 C{L+2},160 {L},180 {L-8},210Z")
        return f'<path d="{d}" fill="{c}"/>' + strands([f"M{CX+10},92 C{CX-20},74 {L+20},90 {L+6},150", f"M{CX+16},90 C{R-8},104 {R+2},150 {R+4},200"])
    if st == 'pixie':
        d = (f"M{L},150 C{L-8},84 {L+20},40 {CX},38 C{R-16},40 {R+8},84 {R+2},150 C{R-6},122 {R-10},104 {R-18},96 "
             f"C{CX+20},106 {CX-30},112 {L+14},124 C{L+8},132 {L+4},140 {L},150Z")
        return f'<path d="{d}" fill="{c}"/>' + strands([f"M{R-18},96 C{CX+10},86 {CX-30},96 {L+16},122", f"M{R-14},80 C{CX},60 {CX-40},70 {L+10},110"])
    if st == 'afro':
        return ''
    if st == 'bun':
        d = (f"M{L-2},150 C{L-8},84 {L+20},44 {CX},42 C{R-20},44 {R+8},84 {R+2},150 C{R-4},118 {R-12},98 {R-26},90 "
             f"C{CX+20},82 {CX-20},82 {L+26},90 C{L+12},98 {L+4},118 {L-2},150Z")
        return f'<path d="{d}" fill="{c}"/>' + strands([f"M{L+26},90 C{CX-30},60 {CX-10},48 {CX},44", f"M{R-26},90 C{CX+30},60 {CX+10},48 {CX},44"])
    return ''

def clothes(p):
    k, c = p['clothes'], p['top']
    base = f'<path d="M12,362 C18,312 72,292 {CX},290 C228,292 282,312 288,362Z" fill="{c}"/>'
    sh = f'<path d="M12,362 C18,312 72,292 {CX},290 C228,292 282,312 288,362Z" fill="url(#clothshade)"/>'
    if k == 'jumper':
        return base + sh + f'<path d="M{CX-34},292 C{CX-26},316 {CX+26},316 {CX+34},292" fill="none" stroke="{shade(c,-.25)}" stroke-width="7" stroke-linecap="round"/>'
    if k == 'rollneck':
        return base + sh + f'<path d="M{CX-32},258 L{CX-36},300 C{CX-10},312 {CX+10},312 {CX+36},300 L{CX+32},258 C{CX+10},266 {CX-10},266 {CX-32},258Z" fill="{shade(c,.06)}"/>' + ''.join(f'<path d="M{CX-34},{270+i*9} C{CX-10},{278+i*9} {CX+10},{278+i*9} {CX+34},{270+i*9}" stroke="{shade(c,-.2)}" stroke-width="1.6" fill="none" opacity=".6"/>' for i in range(4))
    if k == 'blazer':
        shirt = p.get('shirt', '#f3efe6')
        return (base + sh + f'<path d="M{CX-30},292 L{CX},352 L{CX+30},292 C{CX+10},298 {CX-10},298 {CX-30},292Z" fill="{shirt}"/>'
                f'<path d="M{CX-30},292 L{CX-14},306 L{CX},300 L{CX+14},306 L{CX+30},292 L{CX+22},286 L{CX},296 L{CX-22},286Z" fill="{shade(shirt,-.06)}"/>'
                f'<path d="M{CX-30},292 L{CX-6},362 L{CX-52},362 L{CX-60},318Z" fill="{shade(c,.1)}"/><path d="M{CX+30},292 L{CX+6},362 L{CX+52},362 L{CX+60},318Z" fill="{shade(c,.1)}"/>')
    if k == 'cardigan':
        tee = p.get('shirt', '#f3efe6')
        return (base + sh + f'<path d="M{CX-36},292 C{CX-20},326 {CX+20},326 {CX+36},292 L{CX+24},362 L{CX-24},362Z" fill="{tee}"/>'
                f'<path d="M{CX-36},292 L{CX-24},362" stroke="{shade(c,-.25)}" stroke-width="3"/><path d="M{CX+36},292 L{CX+24},362" stroke="{shade(c,-.25)}" stroke-width="3"/>'
                + ''.join(f'<circle cx="{CX+22-i*0.5}" cy="{330+i*14}" r="2.6" fill="{shade(c,-.35)}"/>' for i in range(3)))
    if k == 'blouse':
        return (base + sh + f'<path d="M{CX-30},292 C{CX-18},330 {CX+18},330 {CX+30},292" fill="{shade(p["skin"],-.04)}"/>'
                f'<path d="M{CX-34},292 L{CX-18},322 L{CX-4},300Z M{CX+34},292 L{CX+18},322 L{CX+4},300Z" fill="{shade(c,.12)}"/>')
    if k == 'shirt':
        return (base + sh + f'<path d="M{CX-28},290 L{CX-8},316 L{CX},298 L{CX+8},316 L{CX+28},290 L{CX+18},284 L{CX},294 L{CX-18},284Z" fill="{shade(c,.12)}"/>'
                + ''.join(f'<circle cx="{CX}" cy="{318+i*16}" r="2.4" fill="{shade(c,-.3)}"/>' for i in range(3)))
    return base + sh

def svg(p):
    w, chin, jaw = p['w'], p['chin'], p.get('jaw', 0)
    skin = p['skin']; sl, sd, sdd = shade(skin, .18), shade(skin, -.14), shade(skin, -.3)
    hairc = p['hair']; brow = p.get('brow', shade(hairc, -.15))
    fem = p['sex'] == 'f'
    ey = 160; ex = 31
    mix=lambda a,b,t:'#%02x%02x%02x'%tuple(int(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t) for i in (1,3,5))
    lip = p.get('lip', mix(skin,'#9a3f42',.45) if not fem else '#b5525a')
    iris = p['eyes']
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 362" width="300" height="362">',
           '<defs>',
           f'<radialGradient id="bg" cx="50%" cy="38%" r="70%"><stop offset="0" stop-color="#7a3a16"/><stop offset=".55" stop-color="#3a1a0c"/><stop offset="1" stop-color="#1c0d06"/></radialGradient>',
           f'<radialGradient id="skin" cx="44%" cy="40%" r="65%"><stop offset="0" stop-color="{sl}"/><stop offset=".55" stop-color="{skin}"/><stop offset="1" stop-color="{sd}"/></radialGradient>',
           f'<linearGradient id="neck" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{sdd}"/><stop offset=".45" stop-color="{sd}"/><stop offset="1" stop-color="{skin}"/></linearGradient>',
           '<linearGradient id="clothshade" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#000" stop-opacity=".35"/><stop offset=".3" stop-color="#000" stop-opacity="0"/><stop offset=".75" stop-color="#fff" stop-opacity=".06"/><stop offset="1" stop-color="#000" stop-opacity=".3"/></linearGradient>',
           '<radialGradient id="warm" cx="80%" cy="90%" r="80%"><stop offset="0" stop-color="#ff9a40" stop-opacity=".28"/><stop offset="1" stop-color="#ff9a40" stop-opacity="0"/></radialGradient>',
           f'<pattern id="stub" width="5" height="5" patternUnits="userSpaceOnUse"><circle cx="1.5" cy="1.5" r=".7" fill="{shade(hairc,-.2)}" opacity=".35"/><circle cx="4" cy="3.8" r=".6" fill="{shade(hairc,-.2)}" opacity=".3"/></pattern>',
           f'<clipPath id="face"><path d="{face_path(w, chin, jaw)}"/></clipPath>',
           '</defs>',
           ]
    if not p.get('clear'): out += ['<rect width="300" height="362" fill="url(#bg)"/>','<circle cx="250" cy="330" r="160" fill="url(#warm)"/>']
    out.append('<g class="hd">'+hair_back(p)+'</g>')
    # neck and shoulders
    out.append(f'<path d="M{CX-27},214 L{CX-29},296 C{CX-10},306 {CX+10},306 {CX+29},296 L{CX+27},214Z" fill="url(#neck)"/>')
    out.append(clothes(p))
    if p.get('necklace'):
        out.append(f'<path d="M{CX-30},294 C{CX-16},318 {CX+16},318 {CX+30},294" stroke="#e8c37a" stroke-width="2" fill="none"/><circle cx="{CX}" cy="316" r="4" fill="#f2d48c"/>')
    out.append('<g class="hd">')
    # ears
    for s in (-1, 1):
        x = CX + s * (w - 2)
        out.append(f'<ellipse cx="{x}" cy="164" rx="12" ry="21" fill="{skin}"/><path d="M{x+s*-2},150 C{x+s*6},154 {x+s*6},172 {x+s*-1},178" stroke="{sdd}" stroke-width="2" fill="none" opacity=".5"/>')
        if p.get('earring'):
            out.append(f'<circle cx="{x}" cy="186" r="3.6" fill="#f2d48c"/>')
    # face
    out.append(f'<path d="{face_path(w, chin, jaw)}" fill="url(#skin)"/>')
    out.append(f'<g clip-path="url(#face)"><ellipse cx="{CX}" cy="92" rx="{w}" ry="38" fill="{sdd}" opacity=".18"/>'
               f'<ellipse cx="{CX-w*.62}" cy="196" rx="20" ry="13" fill="#e2707a" opacity="{.18 if fem else .09}"/><ellipse cx="{CX+w*.62}" cy="196" rx="20" ry="13" fill="#e2707a" opacity="{.18 if fem else .09}"/>'
               + (f'<path d="{face_path(w, chin, jaw)}" fill="url(#stub)" clip-path="url(#jawonly)"/>' if p.get('stubble') else '') + '</g>')
    if p.get('stubble'):
        out.append(f'<clipPath id="jawonly"><rect x="0" y="{186+jaw}" width="300" height="100"/></clipPath>')
    if p.get('beard'):
        bc = p.get('beardc', hairc)
        out.append(f'<path d="M{CX-w+4},170 C{CX-w+2},{214+jaw} {CX-chin-20},{262+jaw} {CX},{266+jaw} C{CX+chin+20},{262+jaw} {CX+w-2},{214+jaw} {CX+w-4},170 '
                   f'C{CX+w-14},196 {CX+40},206 {CX+30},220 C{CX+20},212 {CX-20},212 {CX-30},220 C{CX-40},206 {CX-w+14},196 {CX-w+4},170Z" fill="{bc}"/>'
                   f'<path d="M{CX-30},217 C{CX-16},206 {CX+16},206 {CX+30},217 C{CX+18},212 {CX-18},212 {CX-30},217Z" fill="{shade(bc,-.1)}"/>')
    # age lines
    if p.get('lines'):
        out.append(f'<path d="M{CX-22},196 C{CX-30},208 {CX-30},218 {CX-26},226 M{CX+22},196 C{CX+30},208 {CX+30},218 {CX+26},226" stroke="{sdd}" stroke-width="1.8" fill="none" opacity=".4" stroke-linecap="round"/>'
                   f'<path d="M{CX-ex-20},{ey+6} l-6,4 M{CX-ex-20},{ey+2} l-7,0 M{CX+ex+20},{ey+6} l6,4 M{CX+ex+20},{ey+2} l7,0" stroke="{sdd}" stroke-width="1.3" opacity=".35" stroke-linecap="round"/>')
    # eyes
    for s in (-1, 1):
        x = CX + s * ex
        ew, eh = (15.5, 8.6) if not fem else (16, 9.4)
        out.append(f'<g class="eye">')
        out.append(f'<path d="M{x-ew},{ey} C{x-ew*.5},{ey-eh*1.25} {x+ew*.5},{ey-eh*1.25} {x+ew},{ey} C{x+ew*.5},{ey+eh*.95} {x-ew*.5},{ey+eh*.95} {x-ew},{ey}Z" fill="#fbf7f2"/>')
        out.append(f'<clipPath id="eye{s}"><path d="M{x-ew},{ey} C{x-ew*.5},{ey-eh*1.25} {x+ew*.5},{ey-eh*1.25} {x+ew},{ey} C{x+ew*.5},{ey+eh*.95} {x-ew*.5},{ey+eh*.95} {x-ew},{ey}Z"/></clipPath>')
        out.append(f'<g clip-path="url(#eye{s})"><g class="iris"><circle cx="{x+1}" cy="{ey}" r="7.4" fill="{iris}"/><circle cx="{x+1}" cy="{ey}" r="7.4" fill="none" stroke="{shade(iris,-.45)}" stroke-width="1.4"/>'
                   f'<circle cx="{x+1}" cy="{ey}" r="3.4" fill="#120a06"/><circle cx="{x+3.4}" cy="{ey-2.6}" r="1.9" fill="#fff"/></g>'
                   f'<path d="M{x-ew},{ey-eh*1.3} L{x+ew},{ey-eh*1.3} L{x+ew},{ey-eh*.35} C{x},{ey-eh*.9} {x},{ey-eh*.9} {x-ew},{ey-eh*.35}Z" fill="{sd}" opacity=".35"/></g>')
        out.append(f'<path d="M{x-ew-1},{ey+.5} C{x-ew*.5},{ey-eh*1.3} {x+ew*.5},{ey-eh*1.3} {x+ew+1},{ey-.5}" stroke="#2a1810" stroke-width="{2.8 if fem else 2.3}" fill="none" stroke-linecap="round"/>')
        out.append(f'<path d="M{x-ew+2},{ey-eh*1.55} C{x-ew*.4},{ey-eh*2.2} {x+ew*.5},{ey-eh*2.1} {x+ew+1},{ey-eh*1.3}" stroke="{sdd}" stroke-width="1.3" fill="none" opacity=".45"/>')
        if not fem: out.append('</g>')
        if fem:
            out.append(f'<path d="M{x+s*ew},{ey-.5*s if s>0 else ey} l{s*4},-3.5 M{x+s*(ew-4)},{ey-eh*.8} l{s*2.5},-3.5" stroke="#2a1810" stroke-width="1.6" stroke-linecap="round"/>')
            out.append('</g>')
        out.append(f'<path d="M{x-ew+3},{ey+eh*.75} C{x-4},{ey+eh*1.2} {x+4},{ey+eh*1.2} {x+ew-3},{ey+eh*.75}" stroke="{sdd}" stroke-width="1" fill="none" opacity=".35"/>')
        # brows
        bw = 4.2 if not fem else 3.0
        out.append(f'<path class="brow {"L" if s<0 else "R"}" d="M{x-16},{ey-17+(2 if s<0 else 0)} C{x-6},{ey-24 - p.get("browlift",0)} {x+6},{ey-24 - p.get("browlift",0)} {x+16},{ey-18}" stroke="{brow}" stroke-width="{bw}" fill="none" stroke-linecap="round"/>')
    # nose
    out.append(f'<path d="M{CX-3},{ey+4} C{CX-6},{ey+22} {CX-12},{ey+32} {CX-11},{ey+38} C{CX-6},{ey+43} {CX+6},{ey+43} {CX+11},{ey+38}" stroke="{sdd}" stroke-width="2.2" fill="none" opacity=".55" stroke-linecap="round"/>'
               f'<ellipse cx="{CX+2}" cy="{ey+24}" rx="3" ry="10" fill="{sl}" opacity=".45"/>'
               f'<path d="M{CX-8},{ey+39} q3,2 5,0 M{CX+3},{ey+39} q3,2 5,0" stroke="{sdd}" stroke-width="1.8" fill="none" opacity=".6" stroke-linecap="round"/>')
    # mouth (a warm smile; the group is what moves when they talk)
    my = ey + 60 + p.get('mouthy', 0); mw = 25 if fem else 26
    teeth = p.get('teeth', True)
    for kind in ('m2', 'm1', 'm0'):
      if kind == 'm1': out.append(f'<g class="m m1" transform="translate(0 {my-5}) scale(1 .5) translate(0 {-(my-5)})">')
      else: out.append(f'<g class="m {kind}">')
      if kind != 'm0':
        out.append(f'<path d="M{CX-mw},{my-5} C{CX-10},{my+3} {CX+10},{my+3} {CX+mw},{my-5} C{CX+16},{my+18} {CX-16},{my+18} {CX-mw},{my-5}Z" fill="#5a1e1e"/><path d="M{CX-mw-3},{my-6} q-4,2 -5,-2 M{CX+mw+3},{my-6} q4,2 5,-2" stroke="{sdd}" stroke-width="1.6" fill="none" opacity=".5" stroke-linecap="round"/>'
                   f'<path d="M{CX-mw+4},{my} C{CX-10},{my+4.5} {CX+10},{my+4.5} {CX+mw-4},{my-1} L{CX+mw-9},{my+6} C{CX},{my+9} {CX},{my+9} {CX-mw+9},{my+6}Z" fill="#fbf6ee"/>'
                   f'<path d="M{CX-mw},{my-5} C{CX-12},{my-8} {CX-4},{my-6} {CX},{my-5} C{CX+4},{my-6} {CX+12},{my-8} {CX+mw},{my-5} C{CX+10},{my+1} {CX-10},{my+1} {CX-mw},{my-5}Z" fill="{lip}"/>'
                   f'<path d="M{CX-mw+4},{my+2} C{CX-12},{my+19} {CX+12},{my+19} {CX+mw-4},{my+2} C{CX+12},{my+14} {CX-12},{my+14} {CX-mw+4},{my+2}Z" fill="{shade(lip,.08)}"/>'
                   f'<path d="M{CX-8},{my+13} C{CX-3},{my+15} {CX+3},{my+15} {CX+8},{my+13}" stroke="#fff" stroke-width="1.4" opacity=".35" fill="none"/>')
      else:
        out.append(f'<path d="M{CX-mw},{my} C{CX-12},{my-5} {CX-4},{my-4} {CX},{my-3} C{CX+4},{my-4} {CX+12},{my-5} {CX+mw},{my} C{CX+10},{my+2} {CX-10},{my+2} {CX-mw},{my}Z" fill="{lip}"/>'
                   f'<path d="M{CX-mw+2},{my+1} C{CX-10},{my+12} {CX+10},{my+12} {CX+mw-2},{my+1} C{CX+10},{my+4} {CX-10},{my+4} {CX-mw+2},{my+1}Z" fill="{shade(lip,.1)}"/>'
                   f'<path d="M{CX-mw-2},{my-1} q-3,1 -4,-3 M{CX+mw+2},{my-1} q3,1 4,-3" stroke="{sdd}" stroke-width="1.6" fill="none" opacity=".5" stroke-linecap="round"/>')
      out.append('</g>')
    out.append(f'<g class="m m3"><ellipse cx="{CX}" cy="{my+3}" rx="9" ry="11" fill="#4a1616" stroke="{lip}" stroke-width="4.5"/><path d="M{CX-6},{my-4} q6,-3 12,0" stroke="#fff" stroke-width="1.4" opacity=".35" fill="none"/></g>')
    out.append(f'<path d="M{CX-5},{my+22} C{CX-2},{my+24} {CX+2},{my+24} {CX+5},{my+22}" stroke="{sdd}" stroke-width="1.4" fill="none" opacity=".3"/>')
    out.append(hair_front(p))
    # glasses
    if p.get('glasses'):
        g = p['glasses']
        for s in (-1, 1):
            x = CX + s * ex
            out.append(f'<rect x="{x-19}" y="{ey-13}" width="38" height="26" rx="{9 if g!="round" else 13}" fill="rgba(255,255,255,.06)" stroke="{p.get("frame","#2a1a12")}" stroke-width="3"/>')
        out.append(f'<path d="M{CX-12},{ey-4} C{CX-5},{ey-9} {CX+5},{ey-9} {CX+12},{ey-4}" stroke="{p.get("frame","#2a1a12")}" stroke-width="3" fill="none"/>'
                   f'<path d="M{CX-ex-19},{ey-6} L{CX-w+4},{ey-10} M{CX+ex+19},{ey-6} L{CX+w-4},{ey-10}" stroke="{p.get("frame","#2a1a12")}" stroke-width="3"/>')
    out.append('</g>')
    out.append('</svg>')
    res = ''.join(out)
    if p.get('prefix'):
        import re
        pre = p['prefix']
        res = re.sub(r'id="([^"]+)"', lambda m: f'id="{pre}{m.group(1)}"', res)
        res = re.sub(r'url\(#([^)]+)\)', lambda m: f'url(#{pre}{m.group(1)})', res)
    return res

REX = [
 dict(n='R1', sex='m', w=80, chin=30, skin='#efc3a0', hair='#8f8983', hairstyle='swept', eyes='#4a6a8a', clothes='rollneck', top='#5a2f2a', stubble=True, lines=True),
 dict(n='R2', sex='m', w=82, chin=32, jaw=4, skin='#e9b993', hair='#3b2a20', hairstyle='sidepart', eyes='#5a3a22', clothes='blazer', top='#3e4a5c', shirt='#f3efe6'),
 dict(n='R3', sex='m', w=80, chin=30, skin='#b07a4f', hair='#1f1a17', hairstyle='crop', eyes='#3a2416', clothes='cardigan', top='#7a5a3a', shirt='#efe6d6', beard=True, beardc='#2a221d'),
 dict(n='R4', sex='m', w=82, chin=34, skin='#f1c8a6', hair='#bdb8b2', hairstyle='swept', eyes='#5a7a5a', clothes='jumper', top='#2f4a3a', glasses='rect', beard=True, beardc='#c9c4bd', lines=True),
 dict(n='R5', sex='m', w=78, chin=28, skin='#e2a97f', hair='#5a3a22', hairstyle='quiff', eyes='#6a4a2a', clothes='shirt', top='#3f5f7f', stubble=True),
 dict(n='R6', sex='m', w=82, chin=32, skin='#8a5a3b', hair='#1f1a17', hairstyle='curlyshort', eyes='#2a1a10', clothes='blazer', top='#6b2a22', shirt='#f0e8da'),
 dict(n='R7', sex='m', w=80, chin=30, skin='#f3cdb0', hair='#7a3b1e', hairstyle='sidepart', eyes='#3f6a5a', clothes='jumper', top='#8a5a2a', beard=True, beardc='#8a4a28'),
 dict(n='R8', sex='m', w=84, chin=34, jaw=6, skin='#e8b48f', hair='#5d5853', hairstyle='crop', eyes='#4a5a7a', clothes='rollneck', top='#1f2a3a', glasses='round', frame='#6a4020', lines=True, teeth=False),
 dict(n='R9', sex='m', w=80, chin=30, skin='#d39a6a', hair='#2b2420', hairstyle='swept', eyes='#4a2e1a', clothes='cardigan', top='#4a3a5a', shirt='#e8e2d6', stubble=True),
 dict(n='R10', sex='m', w=80, chin=31, skin='#eec09a', hair='#c9a063', hairstyle='quiff', eyes='#4a7aa0', clothes='blazer', top='#5a4a3a', shirt='#dfe8f0'),
]
NINA = [
 dict(n='N1', sex='f', w=72, chin=24, skin='#f2c9aa', hair='#5a3a22', hairstyle='long', eyes='#5a7a4a', clothes='cardigan', top='#b8865a', shirt='#f4ece0', earring=True),
 dict(n='N2', sex='f', w=72, chin=24, skin='#e9b993', hair='#1f1a17', hairstyle='bob', eyes='#3a2416', clothes='blouse', top='#8a2a3a', necklace=True),
 dict(n='N3', sex='f', w=72, chin=24, skin='#8a5a3b', hair='#1f1a17', hairstyle='afro', eyes='#2a1a10', clothes='jumper', top='#d8a24a', earring=True, lip='#8e3a3e'),
 dict(n='N4', sex='f', w=72, chin=24, skin='#f3cdb0', hair='#c9a063', hairstyle='shoulder', eyes='#4a7aa0', clothes='rollneck', top='#5a6a4a'),
 dict(n='N5', sex='f', w=72, chin=24, skin='#efc3a0', hair='#7a3b1e', hairstyle='fringe', eyes='#3f6a5a', clothes='cardigan', top='#2f4a3a', shirt='#f0e6d4', glasses='round', frame='#8a5a2a'),
 dict(n='N6', sex='f', w=72, chin=24, skin='#d39a6a', hair='#2b2420', hairstyle='bun', eyes='#4a2e1a', clothes='blouse', top='#2a5a6a', earring=True, necklace=True),
 dict(n='N7', sex='f', w=72, chin=24, skin='#e8b48f', hair='#9a9590', hairstyle='pixie', eyes='#4a6a8a', clothes='jumper', top='#7a3a4a', lines=True, earring=True),
 dict(n='N8', sex='f', w=72, chin=24, skin='#b07a4f', hair='#3a241a', hairstyle='long', eyes='#3a2416', clothes='blazer', top='#3a3a4a', shirt='#f4efe6', earring=True),
 dict(n='N9', sex='f', w=72, chin=24, skin='#f1c8a6', hair='#8a4a28', hairstyle='bob', eyes='#5a7a4a', clothes='rollneck', top='#c8b8a0', teeth=False, necklace=True),
 dict(n='N10', sex='f', w=72, chin=24, skin='#e2a97f', hair='#4a2e1e', hairstyle='shoulder', eyes='#5a3a22', clothes='cardigan', top='#8a3a2a', shirt='#efe4d2', glasses='rect', frame='#3a2418'),
]

if __name__ == '__main__':
    import os
    os.makedirs('pres', exist_ok=True)
    for p in REX + NINA:
        open(f"pres/{p['n']}.svg", 'w').write(svg(p))
    print('ok', len(REX + NINA))
