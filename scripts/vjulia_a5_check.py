"""Preflight the actual page streams, placements, source populations and indexes."""
from collections import Counter
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile

import numpy as np
from PIL import Image
from PIL import ImageColor
from lxml import etree as E
from reportlab.lib.units import mm

import vjulia_a5_art as art
from dataset import digest

Q = art.Q
PAGE9_LOCATOR = ('v5.7','v5.8','v5.9')
CENTERED_IDS = ('v5.6',*PAGE9_LOCATOR)
EDGE_GRID = ('v5.5',*CENTERED_IDS)
NEXT_FONT = '+AtkinsonHyperlegibleNext-ExtraLightItalic'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def multiply(m, n):
    a,b,c,d,e,f = m
    g,h,i,j,k,l = n
    return (a*g+c*h,b*g+d*h,a*i+c*j,b*i+d*j,a*k+c*l+e,b*k+d*l+f)


def point(matrix,x,y):
    a,b,c,d,e,f = matrix
    return (a*x+c*y+e,b*x+d*y+f)


def same(a,b):
    return len(a) == len(b) and all(abs(float(x)-float(y)) < .018 for x,y in zip(a,b))


def panel_placement(page, panel):
    matrix, clip, rectangle = (1,0,0,1,0,0), None, None
    stack, uses = [], 0
    for ins in Q.parse_content_stream(page,operators='q Q cm re W W* Do'):
        op, arg = str(ins.operator), ins.operands
        if op == 'q':
            stack.append((matrix,clip))
        elif op == 'Q':
            matrix,clip = stack.pop()
        elif op == 'cm':
            matrix = multiply(matrix,tuple(map(float,arg)))
        elif op == 're':
            x,y,w,h = map(float,arg)
            rectangle = (point(matrix,x,y+h),point(matrix,x+w,y))
        elif op in ('W','W*'):
            clip = rectangle
        elif op == 'Do' and str(arg[0]) == '/Map':
            uses += 1
            px,py = art.PANELS[panel]
            w,h = art.PANEL_W,art.PANEL_H
            trim = list(map(float,page.trimbox))
            bleed = list(map(float,page.bleedbox))
            require(clip and same(clip[0],bleed[:2]) and same(clip[1],bleed[2:]),
                    f'Panel {panel+1} does not extend through the full bleed')
            for corner,(u,v) in enumerate(((px,py),(px+w,py+h))):
                got = point(matrix,u*mm/art.SCALE,art.HEIGHT*72-v*mm/art.SCALE)
                require(same(got,trim[2*corner:2*corner+2]),
                        f'Panel {panel+1} has an incorrect physical crop or rotation')
    require(uses==1 and not stack,'A map page must use exactly one clipped master')


def check_panel_grid(page, active, edition, guide=False):
    """Read red cells and letter placements from painted PDF commands."""
    matrix,fill = (1,0,0,1,0,0),None
    stack,red,letters,numbers = [],[],{},{}
    trim = list(map(float,page.trimbox))
    rectangles, filled, framed, captions = [], [], [], []
    rect = None
    font, size, tracking = None, 0, 0

    def reader(xy):
        x,y = xy
        if guide:
            return ((x-trim[0])/mm,(y-trim[1])/mm)
        return ((y-trim[1])/mm,(trim[2]-x)/mm)

    for ins in Q.parse_content_stream(page,operators='q Q cm k re m n S B B* f f* Tf Tc Tm Tj'):
        op,args = str(ins.operator),ins.operands
        if op == 'q':
            stack.append((matrix,fill,font,size,tracking))
        elif op == 'Q':
            matrix,fill,font,size,tracking = stack.pop()
        elif op == 'cm':
            matrix = multiply(matrix,tuple(map(float,args)))
        elif op == 'k':
            fill = tuple(map(float,args))
        elif op == 're':
            x,y,w,h = map(float,args)
            rect = (*reader(point(matrix,x,y)),*reader(point(matrix,x+w,y+h)))
        elif op in ('m','n'):
            rect = None
        elif op in ('S','B','B*','f','f*') and rect is not None:
            rectangles.append(rect)
            if op in ('f','f*'):
                filled.append((rect,fill))
            elif op in ('B','B*'):
                framed.append((rect,fill))
            if op in ('B','B*') and fill == art.PANEL_RED:
                red.append(rect)
            rect = None
        elif op == 'Tf':
            font, size = page.Resources.Font[args[0]], float(args[1])
        elif op == 'Tc':
            tracking = float(args[0])
        elif op == 'Tm':
            baseline = reader(point(multiply(matrix,tuple(map(float,args))),0,0))
        elif op == 'Tj':
            value = str(args[0])
            if edition=='v5.9' and (value in tuple('ABCDEF') or value.startswith(('Panel ','SLSL'))):
                require(str(font.BaseFont).endswith(NEXT_FONT) and size==art.LOCATOR_TYPE_PT and
                        float(font.FontDescriptor.ItalicAngle)<0 and fill==(0,0,0,.617),
                        'Incorrect ExtraLight Italic map lettering')
            if edition=='v5.8' and not guide and (value in tuple('ABCDEF') or value.startswith(('Panel ','SLSL'))):
                face = 'NotoSerif-Italic' if value.startswith('SLSL') else 'NotoSerif-SemiBoldItalic'
                require(str(font.BaseFont).endswith('+'+face) and float(font.FontDescriptor.ItalicAngle)<0
                        and size==9 and fill==(0,0,0,.15), 'Incorrect typeface, size or ink in the map legend')
            if value in tuple('ABCDEF'):
                letters[value] = baseline
            elif guide and value in {f'{n}/6' for n in range(1,7)}:
                numbers[value] = baseline
            elif not guide and value.startswith(('Panel ','SLSL')):
                glyphs = bytes(args[0])
                width = sum(float(font.Widths[b-int(font.FirstChar)]) for b in glyphs)*size/1000
                width += (len(glyphs)-1)*tracking
                require(size==(art.LOCATOR_TYPE_PT if edition=='v5.9' else 9),'Incorrect locator caption type size')
                captions.append((*baseline, width/mm, float(font.FontDescriptor.Descent)*size/1000/mm))
    require(len(red)==1 and len(letters)==6,'Expected six panel letters and one red cell')
    x0,y0,x1,y1 = red[0]
    cw,ch = x1-x0,y1-y0
    col,row = divmod(active,2)
    left,bottom = x0-col*cw,y0-(1-row)*ch
    if not guide:
        if edition == 'v5.3':
            require(same((left,bottom,cw,ch),(13.5,13.5,7.2,5.6)), 'Wrong v5.3 lower-left grid')
        elif edition == 'v5.4':
            box_left = art.PANEL_W-92
            require(same((left,bottom,cw,ch),(box_left+2.2,12.1,7.2,4.6)),
                    'Grid is outside its lower-right legend block')
            bleed = list(map(float,page.bleedbox))
            right, base = reader((bleed[2],bleed[3]))
            expected = (box_left, base, right, 22.6)
            require(sum(same(rect,expected) for rect in rectangles)==1,
                    'Legend background must reach both lower-right edges through bleed')
            require(len(captions)==2 and all(left+3*cw < x and x+width <= art.PANEL_W-12.7 and
                    y+descent >= 12.7 and bottom < y < bottom+2*ch for x,y,width,descent in captions),
                    'Legend captions must fit beside the grid and clear the trim')
        else:
            if edition in PAGE9_LOCATOR:
                media = tuple(map(float,page.mediabox))
                sheet_left,sheet_bottom = reader((media[2],media[1]))
                sheet_right,_ = reader((media[2],media[3]))
                # Golden positions measured in the v5.6 PDF, page 9, from the lower-left
                # corner of the entire sheet when turned for reading. Trim alternates.
                scale = .75 if edition=='v5.9' else 1
                edge = 191.633+3*7.2
                require(same((left-sheet_left,bottom-sheet_bottom,sheet_right-left-3*cw,cw,ch),
                             (edge-21.6*scale,3.175,3.175,7.2*scale,5.6*scale)),
                        'Grid does not match its page 9 corner')
                type_scale = art.LOCATOR_TYPE_PT/9 if edition=='v5.9' else 1
                reference = [(3.175+(y-3.175)*scale,(191.633-2-x)*type_scale)
                             for x,y in ((150.234,10.325),(141.243,4.725))]
                require(len(captions)==2 and all(same((y-sheet_bottom,width),ref)
                        for (_,y,width,_),ref in zip(captions,reference)),
                        'Incorrect locator caption baseline or width')
            else:
                require(same((left+3*cw,bottom,cw,ch),(art.PANEL_W,0,7.2,5.6)),
                        'The six-cell grid itself must touch the bottom and right trim')
            gap = 1.5 if edition=='v5.9' else 2
            require(len(captions)==2 and all(abs(x+w-(left-gap))<.02 and y+desc>bottom and y<bottom+2*ch
                    for x,y,w,desc in captions),'Captions must sit directly to the left of the grid')
            require(not any(x<left-.2 and y<=bottom+.02 and r>=art.PANEL_W-.02 and bottom+2*ch-.02<=t<art.PANEL_H
                            for x,y,r,t in rectangles),'Outer legend box is still present')
    for n,letter in enumerate('ABCDEF'):
        col,row = divmod(n,2)
        x,y = left+col*cw,bottom+(1-row)*ch
        keys = [letters[letter]]
        if guide:
            require(f'{n+1}/6' in numbers,'Missing guide panel number')
            keys.append(numbers[f'{n+1}/6'])
        require(all(x<tx<x+cw and y<ty<y+ch for tx,ty in keys),
                f'Printed letter or number does not match panel {letter}')
        if edition in PAGE9_LOCATOR and not guide:
            colors = [ink for bounds,ink in framed if same(bounds,(x,y,x+cw,y+ch))]
            require(len(colors)==1 and (colors[0]==art.PANEL_RED)==(n==active),
                    f'Incorrect frame or highlight for cell {letter}')
            extensions = []
            if col==2:
                extensions.append((x+cw,y,sheet_right,y+ch))
            if row==1:
                extensions.append((x,sheet_bottom,sheet_right if col==2 else x+cw,bottom))
            require(all(any(ink==colors[0] and same(bounds,ext) for bounds,ink in filled) for ext in extensions),
                    f'Cell {letter} does not carry its color to the edge as on page 9')
    if edition in EDGE_GRID and not guide:
        return [(left,art.PANEL_H-bottom-2*ch,art.PANEL_W,art.PANEL_H)] + [
            (x-.3,art.PANEL_H-y-2.6,x+w+.3,art.PANEL_H-y+.8) for x,y,w,_ in captions]
    return []


def check_illustrated_guide(page, master, edition):
    """Recover all seven printed crops, their panel labels and the overview's join lines."""
    resource = page.Resources.XObject['/GuideMap']
    require(resource.objgen==master.objgen,'Guide must use the same vector master as the first six panels')
    matrix, clip, fill = (1,0,0,1,0,0), None, None
    stack, views, words, rules, red = [], [], [], [], []
    section = None
    locator_words = []
    for ins in Q.parse_content_stream(page,operators='q Q cm k re f f* W W* Do Tf Tm Tj m l S MP'):
        op,args = str(ins.operator),ins.operands
        if op=='MP':
            section = str(args[0])
        elif op=='Tf':
            font,size = page.Resources.Font[args[0]],float(args[1])
        elif op=='q':
            stack.append((matrix,clip,fill))
        elif op=='Q':
            matrix,clip,fill = stack.pop()
        elif op=='cm':
            matrix = multiply(matrix,tuple(map(float,args)))
        elif op=='k':
            fill = tuple(map(float,args))
        elif op=='re':
            x,y,w,h = map(float,args)
            rect = (*point(matrix,x,y),*point(matrix,x+w,y+h))
        elif op in ('W','W*'):
            clip = rect
        elif op in ('f','f*') and fill==art.PANEL_RED:
            red.append(rect)
        elif op=='Do':
            require(str(args[0])=='/GuideMap' and clip is not None,'Unexpected artwork in the guide')
            views.append((clip,matrix))
        elif op=='Tm':
            baseline = point(multiply(matrix,tuple(map(float,args))),0,0)
        elif op=='Tj':
            words.append((str(args[0]),*baseline))
            if edition=='v5.9' and section=='/CF-locator':
                require(str(font.BaseFont).endswith(NEXT_FONT) and size==art.LOCATOR_TYPE_PT and fill==(0,0,0,.617),
                        'Guide locator must match the map locator lettering')
                locator_words.append(str(args[0]))
        elif op=='m':
            start = point(matrix,*map(float,args))
        elif op=='l':
            end = point(matrix,*map(float,args))
        elif op=='S' and len(views)==7 and (edition!='v5.9' or section=='/CF-guide-dividers'):
            rules.append((*start,*end))
    require(len(views)==7,'Expected six map crops and one full map')
    windows = [(x,y,art.PANEL_W,art.PANEL_H) for x,y in art.PANELS] + [(0,0,art.MAP_W,art.MAP_H)]
    for (clip,m),(x,y,w,h) in zip(views,windows,strict=True):
        unit = mm/art.SCALE
        low = point(m,x*unit,art.HEIGHT*72-(y+h)*unit)
        high = point(m,(x+w)*unit,art.HEIGHT*72-y*unit)
        require(same(clip,(*low,*high)), 'Guide crop differs from the corresponding map panel')
    left,bottom,right,top = views[-1][0]
    dx,dy = (right-left)/art.MAP_W,(top-bottom)/art.MAP_H
    require(abs(dx-dy)<.001 and top<min(rect[1] for rect,_ in views[:6])-5.6*mm,
            'The full map must be a separate, undistorted rectangle below the panel diagram')
    for i,((l,b,r,t),_) in enumerate(views[:6]):
        col,row = divmod(i,2)
        first = views[0][0]
        require(abs(l-views[2*col][0][0])<.02 and abs(t-views[row][0][3])<.02 and
                abs((r-l)-(first[2]-first[0]))<.02 and (col==0 or l>views[2*col-2][0][2])
                and (row==0 or t<first[1]),'Incorrect A–F arrangement in the panel diagram')
        keys = [word for word,x,y in words if l<x<r and b-6*mm<y<b]
        require(all(w in keys for w in (art.LETTERS[i],f'{i+1}/6',art.panel_position(i))),
                f'Guide thumbnail {art.LETTERS[i]} is incorrectly captioned')
        px,py = art.PANELS[i]
        require(any(w==art.LETTERS[i] and left+px*dx<x<left+(px+art.PANEL_W)*dx and
                    top-(py+art.PANEL_H)*dy<y<top-py*dy for w,x,y in words),
                f'Full map is missing panel {art.LETTERS[i]} at its geographic position')
    for px in (art.PANELS[2][0],art.PANEL_W,art.PANELS[4][0],art.PANELS[2][0]+art.PANEL_W):
        x = left+px*dx
        require(any(same(s,(x,bottom,x,top)) for s in rules),'Missing column overlap in the overview')
    if edition=='v5.9':
        require(len(rules)==5 and len(locator_words)==24,'Expected four vertical guides, one fold and 24 guide labels')
    for py in ((art.MAP_H/2,) if edition=='v5.9' else (art.PANELS[1][1],art.PANEL_H)):
        y = top-py*dy
        require(any(same(s,(left,y,right,y)) for s in rules),'Missing row overlap in the overview')
    a_labels = [(x,y) for word,x,y in words if word=='A']
    require(len(red)==len(a_labels)==2 and all(any(l<x<r and b<y<t for l,b,r,t in red)
            for x,y in a_labels),'Panel A must be marked in red in both guide diagrams')


def check_title_credit(page, credit):
    matrix = (1,0,0,1,0,0)
    stack, found = [], 0
    for ins in Q.parse_content_stream(page,operators='q Q cm Tf Tm Tj'):
        op,args = str(ins.operator),ins.operands
        if op=='q':
            stack.append(matrix)
        elif op=='Q':
            matrix = stack.pop()
        elif op=='cm':
            matrix = multiply(matrix,tuple(map(float,args)))
        elif op=='Tf':
            font, size = page.Resources.Font[args[0]],float(args[1])
        elif op=='Tm':
            text_matrix = multiply(matrix,tuple(map(float,args)))
        elif op=='Tj' and str(args[0])==credit:
            found += 1
            require(same(text_matrix[:4],(0,1,-1,0)) and size==9.5 and
                    'Italic' in str(font.BaseFont) and float(font.FontDescriptor.ItalicAngle)!=0,
                    'Title credit must be 9.5 pt italic at 90 degrees')
    require(found==1,'Title-page credit must appear exactly once')


def check_coda_type(page, title, urls, edition, folio):
    """Read the printed type and verify the artist has a separate section below the atlas URL."""
    headings = {'Project reference','Cartofreako','Benjamin De Kosnik','Observations',
                'Groundstations','Cartography','Source edition'}
    footer = f'Brooklyn  /  Coda  /  A5 {edition}'
    positions = {}
    for ins in Q.parse_content_stream(page,operators='Tf Tm Tj'):
        args = ins.operands
        if str(ins.operator)=='Tf':
            font, size = page.Resources.Font[args[0]],float(args[1])
        elif str(ins.operator)=='Tm':
            x,y = map(float,args[-2:])
        else:
            value = str(args[0])
            if value in (str(folio),footer):
                expected = 6
            elif value=='Coda':
                expected = 23
            elif value==title:
                expected = 14
            elif value in headings:
                expected = 11
            elif value in urls.values():
                expected = 9.5
            else:
                expected = 9
            require(size==expected and ('Bold' in str(font.BaseFont))==
                    (value=='Coda' or value in headings or value==str(folio)),f'Wrong Coda type for {value}')
            positions[value] = (x,y)
    order = ['Coda','Project reference',title,urls['work'],'Cartofreako',urls['cartofreako'],
             'Benjamin De Kosnik',urls['artist'],'Observations','Groundstations','Cartography','Source edition']
    require(all(k in positions for k in order) and str(folio) in positions and footer in positions and
            all(abs(positions[k][0]-17*mm)<.02 for k in order) and
            all(positions[a][1]>positions[b][1]+4*mm for a,b in zip(order,order[1:])) and
            positions[urls['cartofreako']][1]-positions['Benjamin De Kosnik'][1]>=9*mm,
            'Coda sections, URLs or footer are misplaced')


def printed_ids(page, number, edition, chapter_first, last_folio):
    """Read each small catalog number's actual advance, type size and printed baseline."""
    matrix, size = (1,0,0,1,0,0), 0
    font = None
    stack, found = [], {}
    trim = list(map(float, page.trimbox))
    for ins in Q.parse_content_stream(page, operators='q Q cm Tf Tm Tj TJ'):
        op, args = str(ins.operator), ins.operands
        if op == 'q':
            stack.append((matrix, size, font))
        elif op == 'Q':
            matrix, size, font = stack.pop()
        elif op == 'cm':
            matrix = multiply(matrix, tuple(map(float,args)))
        elif op == 'Tf':
            font, size = page.Resources.Font[args[0]], float(args[1])
        elif op == 'Tm':
            text_matrix = multiply(matrix,tuple(map(float,args)))
        elif op in ('Tj','TJ') and size < 9:
            ident = str(args[0])
            if edition=='v5.9' and size==art.LOCATOR_TYPE_PT and str(font.BaseFont).endswith(NEXT_FONT):
                continue
            if edition in CENTERED_IDS and number==last_folio and ident in (str(number),f'Brooklyn  /  Coda  /  A5 {edition}') and size==6:
                continue
            require(chapter_first <= number < chapter_first+6 and size == (5 if edition in CENTERED_IDS else 6) and op == 'Tj' and
                    same(text_matrix[:4],(0,1,-1,0)) and
                    ident.isascii() and ident.isdecimal() and ident not in found,
                    f'Unexpected small text on page {number}')
            x,y = point(text_matrix,0,0)
            width = sum(float(font.Widths[b-int(font.FirstChar)]) for b in bytes(args[0]))*size/1000/mm
            found[ident] = ((y-trim[1])/mm,(x-trim[0])/mm,width)
    return found


def check_id_leaders(page, amber):
    path, segments, size = [], 0, 0
    for ins in Q.parse_content_stream(page,operators='K n m l c v y re h S s Tf Tj'):
        op, args = str(ins.operator), ins.operands
        if op=='K':
            require(not same(args,amber),'Starlink label has an amber leader')
        elif op=='n':
            path = []
        elif op in ('S','s'):
            segments += path==['m','l']
            path = []
        elif op=='Tf':
            size = float(args[1])
        elif op=='Tj':
            if size==5 and str(args[0]).isdecimal():
                require(segments==0,'A leader was drawn among the centered Starlink IDs')
        else:
            path.append(op)


def check_uniform_key(page, keys):
    """Read the real key placements, paper and outlined X from the print PDF."""
    from vjulia_a5_layers import key_slug
    matrix = (1,0,0,1,0,0)
    stack, placements = [], []
    section = ''
    for ins in Q.parse_content_stream(page,operators='MP q Q cm Do S s f f* B B* b b*'):
        op,args = str(ins.operator),ins.operands
        if op=='MP':
            section = str(args[0]).removeprefix('/CF-')
        elif op=='q':
            stack.append(matrix)
        elif op=='Q':
            matrix = stack.pop()
        elif op=='cm':
            matrix = multiply(matrix,tuple(map(float,args)))
        elif section.startswith('key-'):
            require(op=='Do' and str(args[0])=='/Symbols' and same(matrix[:4],(0,1,-1,0)),
                    'Each legend row must place its symbol at print size on bare paper')
            placements.append(section)
    require(placements==[key_slug(k['label'].rsplit(' / ',1)[0]) for k in keys],
            'A printed symbol is missing or in the wrong row')
    form = page.Resources.XObject['/Symbols']
    require(same(form.BBox,(0,0,16,16*len(keys))), 'Unexpected print size of the symbol sheet')
    rectangle = False
    for ins in Q.parse_content_stream(form,operators='re n m f f* B B* b b*'):
        op = str(ins.operator)
        if op in ('re','n','m'):
            rectangle = op=='re'
        else:
            require(not rectangle, 'A legend icon has a painted rectangular backplate')
    if 'key-debris' not in placements:
        return
    fill = stroke = width = None
    stack = []
    vertices, closed = [], []
    crosses = []
    for ins in Q.parse_content_stream(form,operators='q Q k K w m l h B B*'):
        op,args = str(ins.operator),ins.operands
        if op=='q':
            stack.append((fill,stroke,width))
        elif op=='Q':
            fill,stroke,width = stack.pop()
        elif op=='k':
            fill = tuple(map(float,args))
        elif op=='K':
            stroke = tuple(map(float,args))
        elif op=='w':
            width = float(args[0])
        elif op=='m':
            vertices = [tuple(map(float,args))]
        elif op=='l':
            vertices.append(tuple(map(float,args)))
        elif op=='h':
            closed = vertices
        elif op in ('B','B*') and len(closed)==12:
            require(fill==(0,0,0,0) and stroke==(0,0,0,1) and width==.25,
                    'The debris key must be white with a 0.25 pt process-black outline')
            xs,ys = zip(*closed)
            crosses.append(((min(xs)+max(xs))/2,(min(ys)+max(ys))/2,max(xs)-min(xs),max(ys)-min(ys)))
    require(len(crosses)==1 and same(crosses[0],(8,(placements.index('key-debris')+.5)*16,7.75,7.75)),
            'Expected one eight-point outlined debris X in its legend row')


def check_orbital_symbols(map_form, key_form, blue, count, master, key_svg, debris_scale, uniform_keys):
    """Check the triangles and the printed span and pen of the X in both forms."""
    color = (' '.join(f'{v:.5f}' for v in blue) + ' k ').encode()
    num = rb'([-+.\d]+)\s+'
    vertex = num + num
    triangle = re.compile(vertex + rb'm\s+' + vertex + rb'l\s+' + vertex + rb'l\s+h\b')
    white = rb'0\.00000 0\.00000 0\.00000 0\.00000 K\s+'
    cross = re.compile(white + num + rb'w.{0,160}?' + vertex + rb'm\s+' + vertex + rb'l\s+' +
                       vertex + rb'm\s+' + vertex + rb'l\s+S', re.DOTALL)
    frame, = master.xpath('//*[@id="observer-image-frame" or @id="st2-image-frame"]')
    group, = E.parse(str(key_svg)).xpath('/*/*[starts-with(@id,"key-") and '
                                         'starts-with(normalize-space(following-sibling::*[1]),"Debris /")]')
    sample, = group
    pen = float(re.search(r'stroke-width:\s*([\d.]+)',sample.attrib['style'])[1])
    a,b,_,_ = art.points(sample.attrib['d'])
    for form, is_key in ((map_form,False),(key_form,True)):
        scale = float(re.search(r'scale\(([^)]+)\)', (group if is_key else frame).attrib['transform'])[1]) * 72
        span = abs(a[0]-b[0])*scale*debris_scale
        expected = (pen*scale*debris_scale,span,span,span,span)
        enlarged_x = False
        todo, seen, total = [form], set(), 0
        while todo:
            obj = todo.pop()
            if obj.objgen in seen:
                continue
            seen.add(obj.objgen)
            todo.extend(child for _,child in obj.Resources.get('/XObject',{}).items())
            content = obj.read_bytes()
            for match in cross.finditer(content):
                width,x1,y1,x2,y2,x3,y3,x4,y4 = map(float,match.groups())
                if same((width,abs(x1-x2),abs(y1-y2),abs(x3-x4),abs(y3-y4)),expected):
                    enlarged_x = True
                    break
            for block in content.split(color)[1:]:
                match = triangle.search(block, 0, 260)
                require(match, 'Catalogued-object paint does not draw a triangle')
                x,y,right,bottom,left,base = map(float,match.groups())
                require(abs(bottom-base)<.02 and abs(x-(left+right)/2)<.02 and bottom>y and
                        math.isclose(bottom-y, (right-left)*math.sqrt(3)/2, abs_tol=.03),
                        'Catalogued-object triangle has incorrect orientation or proportions')
                total += 1
        # The cyclic map can paint additional copies across its projection seam.
        require(total==1 if is_key else total>=count,'Missing blue triangles in the map or key')
        if not is_key or not uniform_keys:
            require(enlarged_x, 'Incorrect size or pen weight for the white debris X')


def compare_reassembled(pdf, chapters):
    """Render the six actual page clips back in register and compare the full master."""
    worst = 0.0
    w,h = art.MAP_W*mm,art.MAP_H*mm
    with tempfile.TemporaryDirectory(prefix='vjulia-seams-') as tmp, Q.Pdf.new() as proof:
        folder = Path(tmp)
        for ch in chapters:
            first = ch['first']-1
            master = proof.copy_foreign(pdf.pages[first].Resources.XObject['/Map'])
            reference = proof.add_blank_page(page_size=(w,h))
            reference.Resources.XObject = Q.Dictionary(Map=master)
            reference.Contents = proof.make_stream(f'{art.SCALE} 0 0 {art.SCALE} 0 0 cm /Map Do'.encode())
            joined = proof.add_blank_page(page_size=(w,h))
            joined.Resources.XObject = Q.Dictionary()
            parts = []
            for panel,(px,py) in enumerate(art.PANELS):
                actual = pdf.pages[first+panel]
                actual.contents_coalesce()
                data, found, _ = actual.Contents.read_bytes().partition(b'/Map Do')
                require(found,'Map drawing missing from page')
                tile = proof.make_stream(data+found+b'\nQ\n')
                tile.Type, tile.Subtype = Q.Name.XObject, Q.Name.Form
                tile.BBox = Q.Array(actual.trimbox)
                tile.Resources = Q.Dictionary(XObject=Q.Dictionary(Map=master))
                joined.Resources.XObject[f'/P{panel}'] = tile
                dx = px*mm-float(actual.trimbox[1])
                dy = float(actual.trimbox[2])+(art.MAP_H-py-art.PANEL_H)*mm
                parts.append(f'q 0 -1 1 0 {dx} {dy} cm /P{panel} Do Q')
            joined.Contents = proof.make_stream('\n'.join(parts).encode())
        proof.save(folder/'seams.pdf')
        # Fit the master to whole pixels on both axes. Poppler otherwise adds a
        # fractional last row in which only artwork extending into bleed is painted.
        subprocess.run(['pdftoppm','-scale-to-x','1100','-scale-to-y',str(round(1100*h/w)),
                        '-aa','no','-aaVector','no','-png',
                        str(folder/'seams.pdf'),str(folder/'map')],check=True)
        files = sorted(folder.glob('map-*.png'))
        require(len(files)==12,'Expected six master/reconstruction pairs')
        for ref,joined in zip(files[::2],files[1::2],strict=True):
            with Image.open(ref) as a, Image.open(joined) as b:
                difference = np.abs(np.asarray(a,dtype=np.int16)-np.asarray(b,dtype=np.int16))
                percentage = 100*float(np.mean(np.max(difference,axis=2)>2))
                worst = max(worst,percentage)
                require(percentage<.2,f'Reassembled map differs from master in {percentage:.3f}% of pixels')
    return round(worst,4)


def check_opening(page, expected, background, foreground):
    matrix = (1,0,0,1,0,0)
    words, fills = [], []
    for ins in Q.parse_content_stream(page,operators='cm k re f f* Tf Tj'):
        op,args = str(ins.operator),ins.operands
        if op=='cm':
            matrix = multiply(matrix,tuple(map(float,args)))
        elif op=='k':
            color = tuple(map(float,args))
        elif op=='re':
            x,y,w,h = map(float,args)
            bounds = (*point(matrix,x,y),*point(matrix,x+w,y+h))
        elif op in ('f','f*'):
            require(same(bounds,page.mediabox) and same(color,background),'Opening ground must fill the bleed in amber')
            fills.append(bounds)
        elif op=='Tf':
            size = float(args[1])
        elif op=='Tj':
            require(same(color,foreground) and size>=40,'Opening must use large wine type')
            words.append(str(args[0]))
    require(len(fills)==1 and ' '.join(words)==expected, 'Incorrect title/date opening')


def validate(path, receipt, source):
    require(digest(path)==receipt['sha256'],'PDF digest differs from the edition receipt')
    edition = receipt['edition']
    expanded = edition=='v5.9'
    total_pages = 66 if expanded else 53
    text = subprocess.check_output(['pdftotext','-raw',str(path),'-'],text=True).split('\f')
    require(len(text)==total_pages+1 and not text[-1].strip(),'Missing extractable publication pages')
    text = [' '.join(p.split()) for p in text[:-1]]
    seen, fonts = set(), set()
    ink = 0
    forms = 0

    def inspect(obj, resources):
        nonlocal ink, forms
        if obj.objgen in seen:
            return
        seen.add(obj.objgen)
        require('/Group' not in obj and '/SMask' not in obj,'Live transparency group')
        for key in ('/ExtGState','/Pattern','/Shading'):
            require(not resources.get(key),f'Unexpected {key} in opaque vector art')
        for _,font in resources.get('/Font',{}).items():
            for font_leaf in font.get('/DescendantFonts',[font]):
                fd = font_leaf.get('/FontDescriptor',{})
                require(any(k in fd for k in ('/FontFile','/FontFile2','/FontFile3')),'Unembedded font')
                fonts.add(str(font_leaf.BaseFont))
        for ins in Q.parse_content_stream(obj,operators='k K rg RG g G sc SC scn SCN cs CS sh BI Tr'):
            if str(ins.operator)=='Tr':
                require(int(ins.operands[0])==0,'Book lettering must use a solid fill')
                continue
            require(str(ins.operator) in ('k','K'),'Unexpected non-CMYK paint')
            vals = list(map(float,ins.operands))
            require(len(vals)==4 and all(0<=v<=1 for v in vals),'Invalid process color')
            ink = max(ink,sum(vals)*100)
        for _,sub in resources.get('/XObject',{}).items():
            require(sub.Subtype==Q.Name.Form,'Unexpected raster or external object')
            if sub.objgen not in seen:
                forms += 1
                inspect(sub,sub.Resources)

    with Q.open(path) as pdf:
        edition = receipt['edition']
        centered = edition in CENTERED_IDS
        require(not pdf.check_pdf_syntax(),'Malformed PDF stream')
        require(pdf.pdf_version=='1.3' and not pdf.is_encrypted,'Expected unencrypted PDF 1.3')
        require(str(pdf.docinfo.get('/GTS_PDFXVersion'))=='PDF/X-1:2001' and
                str(pdf.docinfo.get('/GTS_PDFXConformance'))=='PDF/X-1a:2001','Missing PDF/X-1a declarations')
        require(str(pdf.docinfo.get('/Trapped'))=='/False','Missing trapping state')
        oi, = pdf.Root.OutputIntents
        import hashlib
        require(oi.S==Q.Name.GTS_PDFX and int(oi.DestOutputProfile.N)==4 and
                hashlib.sha256(oi.DestOutputProfile.read_bytes()).hexdigest()==receipt['output_profile_sha256'],
                'Missing or different CMYK output profile')
        require(len(pdf.pages)==len(receipt['pages'])==total_pages,'Incorrect number of interior pages')
        ids_by_page = {}
        for n,p in enumerate(pdf.pages,1):
            media = (0,0,(5.83+.125)*72,(8.27+.25)*72)
            left = 9 if n%2 == 0 else 0
            trim = (left,9,left+5.83*72,9+8.27*72)
            require(all(same(box,media) for box in (p.mediabox,p.cropbox,p.bleedbox)) and
                    same(p.trimbox,trim) and
                    int(p.obj.get('/Rotate',0))==0 and '/Annots' not in p.obj,
                    f'Page {n} has an invalid trim, rotation or annotation')
            inspect(p.obj,p.Resources)
            ids_by_page[n] = printed_ids(p,n,edition,receipt['chapters'][3]['first'],total_pages)
        title = pdf.pages[0]
        require(edition in ('v5.3','v5.4',*EDGE_GRID) and
                receipt['file']==path.name==f'vjulia-starlink-star-light-{edition}-a5.pdf' and
                edition in str(pdf.docinfo.Title) and (edition in EDGE_GRID or edition in text[0]),
                'Edition version differs on the title page, in metadata or in the receipt')
        require('Brooklyn' in text[0] and '1973' in text[0] and '2026' in text[0] and
                not title.Resources.get('/XObject') and
                not list(Q.parse_content_stream(title, operators='Do BI sh S s f f* F B B* b b*')),
                'The title page must contain only text')
        if edition=='v5.8':
            contents = ('Map Year Plates Index '
                        'Complete sky 1973 4–9 10–11 2026 12–17 18–19 '
                        'Observer sky 1973 20–25 26–27 2026 28–33 34–35 '
                        'Global orbits 1973 36–41 42–43 2026 44–49 50–51')
            require(text[1].startswith('Earth observations ') and
                    text[1].partition('Contents ')[2].partition(' Brooklyn / Observations')[0]==contents,
                    'Page 2 must pair both years and their page ranges under each map type')
        if expanded:
            require('Contents' not in text[1] and text[1].startswith('Earth observations ') and
                    text[3].startswith('Contents Map Year Opening Plates Index') and
                    text[4].startswith('Orbital archive notes'), 'Incorrect order of introductory pages')
            title_lines = []
            for ins in Q.parse_content_stream(title,operators='Tf Tj'):
                if str(ins.operator)=='Tf':
                    size = float(ins.operands[1])
                elif size==56:
                    title_lines.append(str(ins.operands[0]))
            require(' '.join(title_lines)==receipt['title'],'The complete title must be set in 56 pt')
        if edition in EDGE_GRID:
            work_title = 'Star light, Star bright, Starlink I see tonight'
            credit = ('astro and orbital astro chart for Julia Bryan-Wilson prepared '
                      '2026-11-29 SF, CA, USA * Devastation Pacific')
            require(work_title==receipt['title'] and work_title in text[0] and work_title in str(pdf.docinfo.Title)
                    and credit==receipt['title_credit'] and credit in text[0] and
                    all(token not in text[0] for token in ('vjulia','Starlink Star Light','v5.','A5')),
                    'Incorrect title, credit or edition line on page 1')
            check_title_credit(title,credit)
            urls = dict(work='https://benjamin.dekosnik.com/star-light-star-bright-starlink-i-see-tonight/',
                        cartofreako='http://cartofreako.org/',artist='https://benjamin.dekosnik.com/')
            require(receipt['coda_urls']==urls and receipt['pages'][-1]['kind']=='coda' and
                    text[-1].startswith('Coda ') and work_title in text[-1] and
                    all(text[-1].count(url)==1 for url in (urls['work'],urls['cartofreako'])) and
                    urls['artist'] in text[-1].split() and 'Benjamin De Kosnik' in text[-1],
                    'Missing Coda heading, project reference or site addresses')
            if centered:
                require('About Benjamin De Kosnik' not in text[-1],'Old Coda heading')
                check_coda_type(pdf.pages[-1],work_title,urls,edition,total_pages)
            else:
                require('About Benjamin De Kosnik' in text[-1],'Missing v5.5 artist heading')
            first_map = 8 if expanded else 4
            require(receipt['pages'][2]['example']==dict(plate='SLSL1',year='1973',first=first_map)
                    and 'Full map' in text[2] and 'lower-right corner' in text[2],
                    'Reading guide example or corner is incorrect')
            check_illustrated_guide(pdf.pages[2],pdf.pages[first_map-1].Resources.XObject['/Map'],edition)
            locator = dict(corner='bottom-right',caption='left',frame=False)
            if edition in PAGE9_LOCATOR:
                locator.update(reference_edition='v5.6',reference_page=9,position_box='MediaBox',
                               grid_inset_mm=dict(right=3.175,bottom=3.175))
                if edition=='v5.8':
                    locator['lettering'] = dict(cells_and_panel='Noto Serif SemiBold Italic',
                                                details='Noto Serif Italic',size_pt=9,cmyk=[0,0,0,.15])
                elif expanded:
                    locator.update(scale=.75,lettering=dict(face='Atkinson Hyperlegible Next ExtraLight Italic',
                                   weight=200,size_pt=5,svg_color='#767676',cmyk=[0,0,0,.617],halo='white'))
            else:
                locator.update(grid_at_trim=True)
            require(receipt['locator']==locator,'Incorrect locator position in the edition receipt')
        else:
            check_panel_grid(pdf.pages[2],0,edition,guide=True)
        if edition == 'v5.4':
            require(receipt['locator']==dict(corner='bottom-right',size_mm=[92,22.6])
                    and 'lower-right corner' in text[2], 'Reading guide or receipt gives the wrong legend location')
        require(receipt['catalogued_symbol']==dict(shape='triangle',color=art.CATALOGUED_BLUE) and
                receipt['debris_linear_scale']==(3 if centered else 1.5) and receipt['reading_type_minimum_pt']==9 and
                receipt['starlink_id_type_pt']==(5 if centered else 6),'Unexpected book symbols or type specifications')
        uniform_keys = 'legend_symbols' in receipt
        if uniform_keys:
            require(receipt['legend_symbols']==dict(size_pt=8,background='none',
                    debris=dict(fill='white',stroke='process black',stroke_pt=.25)), 'Incorrect legend symbol specification')
        if centered:
            require(receipt['starlink_id_placement']==dict(horizontal='center',vertical='above',leaders=False),
                    'Unexpected Starlink label placement')
        ink_profile = art.ProcessInk(art.PRINT_PROFILE)
        blue = ink_profile.color(ImageColor.getrgb(art.CATALOGUED_BLUE))
        amber = ink_profile.color(ImageColor.getrgb(art.AMBER))
        wine = ink_profile.color(ImageColor.getrgb(art.WINE))
        for i,ch in enumerate(receipt['chapters']):
            first=8+i*10 if expanded else 4+i*8
            plate=f'SLSL{1+i//2}'
            phase=('birth','now')[i%2]
            require(ch['plate']==plate and ch['phase']==phase and ch['first']==first,'Chapter order mismatch')
            if expanded:
                name = {'SLSL1':'The complete sky','SLSL2':'Above the Brooklyn horizon',
                        'SLSL3':'The global orbital population'}[plate]
                for folio,kind,title_text in ((first-2,'map title',name),(first-1,'observation date','1 August '+ch['year'])):
                    require(receipt['pages'][folio-1]==dict(kind=kind,plate=plate,year=ch['year']),
                            'Incorrect opening page or observation')
                    check_opening(pdf.pages[folio-1],title_text,amber,wine)
                require(f"{ch['year']} {first-2}–{first-1} {first}–{first+5} {first+6}–{first+7}" in text[3],
                        'Contents page ranges differ from the chapter')
            manifest=json.loads((source/phase/'manifest.json').read_text())
            rec=manifest['plates'][plate]
            for name,entry in rec['sheets'].items():
                art.verified_sheet(source/phase,entry)
                require(ch['sources'][name]=={ext:entry[ext]['sha256'] for ext in ('pdf','svg')},'Source digest mismatch')
            master=E.parse(str(source/phase/rec['sheets']['map']['svg']['file'])).getroot()
            observer_points, debris_points = [], []
            original,groups,ids,starlink=art.features(master,plate,rec['science'],observer_points,debris_points)
            require(ch['groups']==groups and ch['ids']==ids and ch['starlink']==starlink and
                    ch['enlarged_debris']==groups.get('objects-debris',0) and
                    ch['catalogued_triangles']==groups.get('objects-catalogued',0) and
                    [(s['name'],s['xy']) for s in ch['labels']]==[(s['name'],s['xy']) for s in original],
                    'Edition population, named anchors or representative selection differs from the master')
            if expanded:
                from vjulia_a5_layers import plate_layers
                form = pdf.pages[first-1].Resources.XObject['/Map']
                keys = [key.decode() for key in plate_layers(form)]
                expected = {('sky-'+key if plate=='SLSL1' else key) for key in groups}
                require(len(keys)==len(set(keys)) and expected<=set(keys) and
                        set(form.Resources.XObject.keys())=={'/CF-'+key for key in keys},
                        'A source legend category is missing its own printable vector form')
            if plate=='SLSL1':
                require(ch['groups']==rec['science']['counts'] and
                        {s['name'] for s in ch['labels'] if s.get('host')}==set(rec['science']['host_labels']),
                        'Host names or celestial population differ')
            else:
                require(len(set(ch['ids']))==len(ch['ids'])==rec['science']['plotted']==sum(ch['groups'].values()),
                        'Orbital populations differ')
            shared=set()
            catalog = {obj['norad']:obj['xy'] for obj in starlink}
            found_ids = set()
            master_baselines = {}
            legend_bounds = []
            for panel in range(6):
                folio = first+panel
                page=pdf.pages[folio-1]
                shared.add(page.Resources.XObject['/Map'].objgen)
                panel_placement(page,panel)
                legend_bounds.append(check_panel_grid(page,panel,edition))
                letter = art.LETTERS[panel]
                summary=receipt['pages'][folio-1]
                require(summary==dict(kind='map',plate=plate,year=ch['year'],panel=panel,
                                      letter=letter,number=panel+1) and
                        f'Panel {letter} · {panel+1}/6 · {art.panel_position(panel)}' in text[folio-1] and
                        f"{plate} · Brooklyn · 1 Aug {ch['year']} · p. {folio}" in text[folio-1],
                        f'Map folio or panel caption mismatch on page {folio}')
                positions = ids_by_page[folio]
                placed = [obj for obj in ch['starlink_labels'] if obj['panel']==panel]
                require(Counter(positions.keys())==Counter(obj['norad'] for obj in placed),
                        f'Printed NORAD IDs differ on page {folio}')
                px,py = art.PANELS[panel]
                visible = [(x-px,y-py) for x,y in observer_points
                           if px<=x<=px+art.PANEL_W and py<=y<=py+art.PANEL_H]
                if centered and catalog:
                    check_id_leaders(page,amber)
                for obj in placed:
                    ident = obj['norad']
                    ax,ay = obj['anchor']
                    x,y,width = positions[ident]
                    l,t,r,b = obj['box']
                    inset = .17 if centered else art.SAFE-.01
                    require(ident in catalog and obj['page']==folio and same((ax+px,ay+py),catalog[ident]) and
                            inset<=l<=x<=r<=art.PANEL_W-inset and inset<=t<=y<=b<=art.PANEL_H-inset,
                            f'Incorrect catalog number position for NORAD {ident}')
                    if centered:
                        require(same((x+width/2,(l+r)/2,y),(ax,ax,obj['baseline'])) and
                                x+width<=r and b<=ay-.87 and
                                abs(master_baselines.setdefault(ident,y+py)-y-py)<.018,
                                f'ID is off-center, below its sunburst or shifted at a join: {ident}')
                        require(all(sx-px+.12<=l or sx-px-.12>=r or sy-py+.12<=t or sy-py-.12>=b
                                    for sx,sy in debris_points),f'ID covers a white debris intersection: {ident}')
                    else:
                        require(all(sx+.75<=l or sx-.75>=r or sy+.75<=t or sy-.75>=b for sx,sy in visible),
                                f'Type covers an orbital symbol beside NORAD {ident}')
                found_ids.update(positions)
            require(found_ids==set(catalog), 'A Starlink sunburst has no printed NORAD number')
            require(len(shared)==1,'Panels do not refer to one shared master')
            index=text[first+5]
            notes=text[first+6]
            require('Map index' in index and 'Symbols and counts' in index and
                    'Sources and calculation' in notes and ch['year'] in index and ch['year'] in notes,
                    'A map is missing its immediately following two-page index')
            keyfile=source/phase/rec['sheets']['legend']['svg']['file']
            if ch['catalogued_triangles']:
                check_orbital_symbols(pdf.pages[first-1].Resources.XObject['/Map'],
                                      pdf.pages[first+5].Resources.XObject['/Symbols'],blue,
                                      ch['catalogued_triangles'],master,keyfile,receipt['debris_linear_scale'],uniform_keys)
            _,_,sections,_=art.LEGENDS.legend_content(keyfile,'key')
            if uniform_keys:
                check_uniform_key(pdf.pages[first+5],sections[0]['keys'])
            for key in sections[0]['keys']:
                require(key['label'].replace(' / ',' ') in index,'Source symbol or count missing from index')
            for label in ch['labels']:
                page=label['page']
                entry=' '.join(str(label[k]) for k in ('tag','name','norad') if k in label)
                entry+=f" {art.LETTERS[label['panel']]} / {page}"
                require(page==first+label['panel'] and entry in index and label['display'] in text[page-1],
                        f"Index or map label missing: {label['name']}, p. {page}")
                if 'norad' in label:
                    require(label['norad'] in index and int(label['norad']) in ch['ids'],'Callout lost its source ID')
                if label.get('indexed_by_id'):
                    require(centered and label['norad'] in catalog and 'tag' not in label and
                            label['norad'] in ids_by_page[page] and label['size']==5,
                            'Representative Starlink index row must refer to the printed NORAD ID')
                    continue
                x,y,x2,y2 = label['box']
                require(label['size']>=9 and art.SAFE-.01<=x<x2<=art.PANEL_W-art.SAFE+.01 and
                        art.SAFE-.01<=y<y2<=art.PANEL_H-art.SAFE+.01,'Clipped or tiny map label')
            for panel in range(6):
                items = [s for s in ch['labels']+ch['starlink_labels'] if s['panel']==panel and not s.get('indexed_by_id')]
                labels = [s['box'] for s in items]
                if edition == 'v5.4':
                    left,top = art.PANEL_W-92,art.PANEL_H-22.6
                    require(all(s['box'][2]<=left or s['box'][3]<=top for s in items) and
                            all(s['anchor'][0]<left or s['anchor'][1]<top for s in items),
                            'Corner legend obscures a map label or its object')
                if edition in EDGE_GRID:
                    for l,t,r,b in legend_bounds[panel]:
                        require(all(x2<=l or r<=x or y2<=t or b<=y for x,y,x2,y2 in labels) and
                                all(not (l<=s['anchor'][0]<=r and t<=s['anchor'][1]<=b) for s in items),
                                'Map label or anchor overlaps the corner grid or caption')
                for j,(x,y,x2,y2) in enumerate(labels):
                    require(all(x2<=a or c<=x or y2<=b or d<=y for a,b,c,d in labels[j+1:]),
                            'Overlapping map labels')
        expected_fonts = 4 if expanded else 5 if edition=='v5.8' else 3 if edition in EDGE_GRID else 2
        require(len(receipt['chapters'])==6 and len(fonts)==expected_fonts and ink<=240.01,
                'Wrong chapter count, fonts or ink limit')
        difference = compare_reassembled(pdf,receipt['chapters'])
    subprocess.run(['gs','-q','-dSAFER','-dBATCH','-dNOPAUSE','-dPDFSTOPONERROR',
                    '-sDEVICE=nullpage',str(path)],check=True)
    geometry = 'All 36 full-bleed placements, rotations and red A–F locators verified'
    if edition in EDGE_GRID:
        locator = ('the 75% locators at the page 9 corner on every map' if expanded else
                   'the v5.6 page 9 grid and both caption positions on every map'
                   if edition in PAGE9_LOCATOR else 'edge-aligned grids')
        geometry += f', including {locator} and the seven guide map views'
    elif edition=='v5.4':
        geometry += ', including both flush legend edges'
    return dict(pages=total_pages,map_pages=36,index_pages=12,source_sheets=12,
                maximum_ink_percent=round(ink,2),embedded_fonts=sorted(fonts),vector_forms=forms,
                pdfx='PDF/X-1a:2001 declarations, embedded CMYK output intent and local print preflight',
                geometry=geometry,
                catalogued_triangles=sum(ch['catalogued_triangles'] for ch in receipt['chapters']),
                enlarged_debris_marks=sum(ch['enlarged_debris'] for ch in receipt['chapters']),
                starlink_objects_with_printed_ids=len(set().union(*(set(v) for v in ids_by_page.values()))),
                starlink_id_instances=sum(len(v) for v in ids_by_page.values()),
                maximum_reassembled_pixel_difference_percent=difference,
                indexes='Each six-page map followed by its own indexed names, symbols and sources',
                strict_ghostscript_decode='passed')
