"""Stitch-inspired Pygame drawing. Every numerical value comes from session/data."""
import pygame
import numpy as np
from common import ROOT
from dashboard_layout import DashboardLayout, aspect_fit
from dashboard_session import PAGES, MODE_LABELS
from precision import image_rect_to_view, PRECISION_OPTIONS, CROSSHAIR_HALF_LENGTH_PX
from ui_data import SOURCES

BG = '#0B1326'
LOWEST, LOW, SURFACE, HIGH = '#060E20', '#131B2E', '#171F33', '#222A3D'
TEXT, MUTED, BORDER = '#DAE2FD', '#BCC9CD', '#283044'
PRIMARY, SECONDARY, MINT, WARNING = '#4CD7F6', '#ADC6FF', '#4EDEA3', '#F59E0B'
ERROR = '#FFB4AB'
MODEL_ORDER = ('Baseline', 'Original RL', 'Improved RL', 'Efficient RL')
MODEL_COLORS = (MUTED, SECONDARY, MINT, PRIMARY)


def formatted(value, suffix='', decimals=1, percent=False):
    if value is None:
        return 'N/A'
    return f'{value*(100 if percent else 1):,.{decimals}f}{suffix}'


class DashboardRenderer:
    def __init__(self):
        self.font_cache = {}
        self.buttons, self.selectors, self.text_bounds, self.panels = {}, {}, [], []
        self.chart_bounds = []
        self.layout = None

    def font(self, size, family='body', bold=False):
        pixels = max(10, round(size*self.layout.scale))
        key = pixels, family, bold
        if key not in self.font_cache:
            name = ('SpaceGrotesk.ttf' if family == 'title' else
                    'SpaceMono-Bold.ttf' if family == 'mono' and bold else
                    'SpaceMono-Regular.ttf' if family == 'mono' else
                    'Ubuntu-Medium.ttf' if bold else 'Ubuntu-Regular.ttf')
            path = ROOT/'assets'/'fonts'/name
            font = pygame.font.Font(str(path) if path.exists() else None, pixels)
            if family == 'title' and bold:
                font.set_bold(True)
            self.font_cache[key] = font
        return self.font_cache[key]

    def text(self, value, pos, size=12, color=TEXT, family='body', bold=False, width=None, align='left'):
        text = str(value)
        font = self.font(size, family, bold)
        if width is not None:
            # Compact text to its allocated column without hiding labels.
            while size > 10 and font.size(text)[0] > width:
                size -= 1
                font = self.font(size, family, bold)
        image = font.render(text, True, color)
        rect = image.get_rect()
        setattr(rect, {'left': 'topleft', 'right': 'topright', 'center': 'midtop'}[align], pos)
        self.surface.blit(image, rect)
        self.text_bounds.append(rect)
        return rect

    def paragraph(self, text, rect, size=12, color=MUTED):
        font = self.font(size)
        line, y = '', rect.y
        for word in text.split():
            trial = (line+' '+word).strip()
            if line and font.size(trial)[0] > rect.w:
                self.text(line, (rect.x, y), size, color)
                y += font.get_linesize()+2
                line = word
            else:
                line = trial
        if line:
            self.text(line, (rect.x, y), size, color)
        return y+font.get_linesize()

    def card(self, rect, fill=SURFACE, border=BORDER):
        pygame.draw.rect(self.surface, fill, rect, border_radius=max(4, self.px(10)))
        pygame.draw.rect(self.surface, border, rect, 1, border_radius=max(4, self.px(10)))
        self.panels.append(rect.copy())

    def px(self, value):
        return max(1, round(value*self.layout.scale))

    def icon(self, kind, rect, color=PRIMARY):
        c = pygame.Color(color)
        x, y, w, h = rect
        cx, cy = rect.center
        if kind == 'camera':
            pygame.draw.rect(self.surface, c, rect.inflate(-2, -5), 1, border_radius=3)
            pygame.draw.circle(self.surface, c, (cx, cy), max(2, w//5), 1)
        elif kind == 'analytics':
            for i, ratio in enumerate((.4, .8, .6)):
                pygame.draw.rect(self.surface, c, (x+i*w/3, y+h*(1-ratio), max(2, w/5), h*ratio), border_radius=1)
        elif kind == 'comparison':
            pygame.draw.line(self.surface, c, (x, y+h//3), (x+w, y+h//3), 1)
            pygame.draw.line(self.surface, c, (x, y+2*h//3), (x+w, y+2*h//3), 1)
            pygame.draw.lines(self.surface, c, False, [(x+w-4,y+h//3-3),(x+w,y+h//3),(x+w-4,y+h//3+3)], 1)
            pygame.draw.lines(self.surface, c, False, [(x+4,y+2*h//3-3),(x,y+2*h//3),(x+4,y+2*h//3+3)], 1)
        elif kind == 'info':
            pygame.draw.circle(self.surface, c, rect.center, w//2, 1)
            pygame.draw.line(self.surface, c, (cx, cy), (cx, y+h-4), 1)
            pygame.draw.circle(self.surface, c, (cx, y+4), 1)
        elif kind == 'fullscreen':
            for dx, dy in ((0,0),(1,0),(0,1),(1,1)):
                ax, ay = x+dx*w, y+dy*h
                pygame.draw.lines(self.surface, c, False,
                                  [(ax+(1-2*dx)*5,ay),(ax,ay),(ax,ay+(1-2*dy)*5)], 1)

    def button(self, command, label, rect, active=False, fill=None, icon=None):
        rect = pygame.Rect(rect)
        self.buttons[command] = rect
        pygame.draw.rect(self.surface, fill or (HIGH if active else LOWEST), rect, border_radius=self.px(5))
        pygame.draw.rect(self.surface, PRIMARY if active else BORDER, rect, 1, border_radius=self.px(5))
        color = PRIMARY if active else TEXT
        if fill == '#1BBD85':
            color = '#002113'
        inset = self.px(8)
        if icon:
            self.icon(icon, pygame.Rect(rect.x+inset, rect.centery-self.px(6), self.px(13), self.px(13)), color)
            self.text(label, (rect.x+inset+self.px(19), rect.centery-self.px(7)), 12, color,
                      width=rect.w-inset*2-self.px(19))
        else:
            self.text(label, (rect.centerx, rect.centery-self.px(7)), 12, color, align='center', width=rect.w-inset)

    def select(self, key, label, value, options, rect):
        label_h = self.px(17)
        self.text(label, rect.topleft, 11, MUTED)
        box = pygame.Rect(rect.x, rect.y+label_h, rect.w, rect.h-label_h)
        self.button('dropdown_'+key, value, box)
        self.text('v', (box.right-self.px(11), box.centery-self.px(7)), 11, MUTED)
        self.selectors[key] = dict(rect=box, options=options)

    def draw(self, surface, session, data, dpi=96, fullscreen=False, popup=None):
        self.surface = surface
        self.layout = DashboardLayout(surface.get_size(), dpi)
        self.buttons, self.selectors, self.text_bounds, self.panels = {}, {}, [], []
        self.chart_bounds = []
        surface.fill(BG)
        self.header(session, fullscreen)
        if session.page == PAGES[0]:
            self.live(session)
        elif session.page == PAGES[1]:
            self.analytics(data)
        elif session.page == PAGES[2]:
            self.comparison(data)
        else:
            self.information(session, data)
        self.text(session.status, (self.layout.pad, surface.get_height()-self.layout.footer_height),
                  11, MUTED, width=surface.get_width()-2*self.layout.pad)
        if popup and popup in self.selectors:
            self.popup(popup)
        return self.layout

    def header(self, session, fullscreen):
        r, u = self.layout.header, self.layout.scale
        self.card(r, LOW)
        p = self.px(10)
        self.icon('camera', pygame.Rect(r.x+p, r.y+p, self.px(26), self.px(28)))
        self.text('PanTilt AI', (r.x+self.px(46), r.y+self.px(9)), 15, family='title', bold=True)
        self.text('Virtual Camera Tracking', (r.x+self.px(46), r.y+self.px(29)), 11, MUTED)
        two_rows = self.layout.header_height > self.px(60)
        nav_width = self.px(620)
        nav_x = r.x+p if two_rows else r.centerx-nav_width//2
        nav_y = r.y+self.px(49) if two_rows else r.centery-self.px(16)
        widths = (124, 177, 151, 168)
        icons = ('camera', 'analytics', 'comparison', 'info')
        for page, width, icon in zip(PAGES, widths, icons):
            box = pygame.Rect(nav_x, nav_y, self.px(width)-self.px(3), self.px(31))
            self.button('page_'+page, page, box, session.page == page, icon=icon)
            nav_x += self.px(width)
        state = ('Complete' if session.env.t == session.env.steps else
                 'Tracking' if session.running else 'Paused' if session.env.t else 'Ready')
        status_x = r.right-self.px(155)
        pygame.draw.circle(self.surface, MINT, (status_x, r.y+self.px(24)), self.px(3))
        self.text(state, (status_x+self.px(9), r.y+self.px(16)), 11, MINT)
        self.button('Fullscreen', '', pygame.Rect(r.right-self.px(40), r.y+self.px(10), self.px(29), self.px(30)),
                    fullscreen, icon=None)
        self.icon('fullscreen', pygame.Rect(r.right-self.px(32), r.y+self.px(18), self.px(13), self.px(13)))

    def live(self, session):
        rects = self.layout.live()
        m = session.metrics()
        for key, title, resolution in (('overview','Simulation Overview','800 x 600'),
                                        ('feed','Live Camera Feed','400 x 300')):
            r = rects[key]
            self.card(r)
            self.text(title, (r.x+self.px(10),r.y+self.px(10)), 13, family='title', bold=True)
            self.text(resolution, (r.right-self.px(10),r.y+self.px(11)), 10,
                      PRIMARY if key == 'overview' else MINT, 'mono', align='right')
            if key == 'feed':
                self.text('Visible' if m['detection'] else 'Lost',
                          (r.right-self.px(130),r.y+self.px(11)),11,MINT if m['detection'] else ERROR)
            footer = self.px(39)
            image_area = pygame.Rect(r.x+self.px(9), r.y+self.px(35), r.w-self.px(18), r.h-self.px(35)-footer)
            view = aspect_fit(image_area)
            pygame.draw.rect(self.surface, LOWEST, image_area, border_radius=4)
            self.image(session.env.world_frame() if key == 'overview' else session.env.frame(), view)
            if key == 'overview':
                sx, sy = view.w/800, view.h/600
                camera = pygame.Rect(round(view.x+session.env.camera[0]*sx),round(view.y+session.env.camera[1]*sy),
                                     round(400*sx),round(300*sy))
                pygame.draw.rect(self.surface, PRIMARY, camera, 1)
                self.crosshair(camera.center, max(3, round(6*sx)))
                pygame.draw.circle(self.surface, PRIMARY, camera.center, max(1, round(session.precision_tolerance*sx)), 1)
                self.text('Human overview; one camera footprint', (r.x+self.px(10),r.bottom-self.px(26)), 10, MUTED,
                          width=r.w-self.px(20))
            else:
                self.surface.set_clip(view)
                scale = view.w/400
                self.crosshair(view.center, max(3, round(CROSSHAIR_HALF_LENGTH_PX*scale)))
                pygame.draw.circle(self.surface, PRIMARY, view.center, max(1, round(session.precision_tolerance*scale)), 1)
                if m['detection']:
                    detection = m['detection']
                    pygame.draw.rect(self.surface, MINT, image_rect_to_view(detection.bbox, view), 1)
                    point=(round(view.x+detection.center[0]*view.w/400),round(view.y+detection.center[1]*view.h/300))
                    pygame.draw.line(self.surface, PRIMARY, view.center, point, 1)
                    pygame.draw.circle(self.surface, WARNING, point, max(2, round(2*scale)))
                self.surface.set_clip(None)
                errors = m['visual_errors']
                labels = ('dx','dy','|e|')
                for i, label in enumerate(labels):
                    value = 'N/A' if errors is None else f'{errors[i]:+.3f}' if i < 2 else f'{errors[i]:.3f}'
                    self.text(f'{label} {value}'+(' px' if i==2 else ''), (r.x+self.px(8)+i*(r.w-self.px(16))/3,r.bottom-self.px(27)),
                              12, MINT if i == 2 else TEXT, 'mono', width=(r.w-self.px(16))/3-self.px(3))
        self.controls(session, rects['controls'])
        self.metric_cards(session, m, rects['metrics'])
        self.live_graph(session, m, rects['graph'])

    def image(self, frame, rect):
        image = pygame.surfarray.make_surface(np.ascontiguousarray(frame[:, :, ::-1].transpose(1,0,2)))
        self.surface.blit(pygame.transform.smoothscale(image, rect.size), rect)

    def crosshair(self, point, size):
        x, y = point
        pygame.draw.line(self.surface, MUTED, (x-size,y),(x+size,y),1)
        pygame.draw.line(self.surface, MUTED, (x,y-size),(x,y+size),1)

    def controls(self, session, r):
        self.card(r)
        p, gap = self.px(10), self.px(6)
        self.text('Simulation Controls', (r.x+p,r.y+p), 13, family='title', bold=True)
        buttons_w = self.px(154)
        x = r.right-p-buttons_w
        for command, label in (('Start','Resume' if session.env.t and not session.running else 'Start'),('Pause','Pause'),('Reset','Reset')):
            width = buttons_w//3-gap//2
            self.button(command, label, (x,r.y+self.px(7),width,self.px(25)), fill='#1BBD85' if command == 'Start' else None)
            x += width+gap
        available = r.h-self.px(40)-p
        field_h = available//2
        col_w = (r.w-2*p-gap)//2
        first_y = r.y+self.px(39)
        mode_options = [(MODE_LABELS.get(name,name),'mode_'+name) for name in session.controllers]
        self.select('mode','Controller',MODE_LABELS.get(session.mode,session.mode),mode_options,
                    pygame.Rect(r.x+p,first_y,col_w,field_h-self.px(5)))
        self.select('motion','Target motion',session.pattern.title(),[(v.title(),'pattern_'+v) for v in ('slow','fast','circular','random')],
                    pygame.Rect(r.x+p+col_w+gap,first_y,col_w,field_h-self.px(5)))
        y = first_y+field_h
        for index, (name, values, selected) in enumerate((('Tolerance (px)',PRECISION_OPTIONS,session.precision_tolerance),
                                                         ('Simulation speed',(.5,1.,2.,4.),session.speed))):
            left = r.x+p+index*(col_w+gap)
            self.text(name,(left,y),11,MUTED)
            for i,value in enumerate(values):
                box = pygame.Rect(left+i*col_w/4,y+self.px(18),col_w/4-self.px(2),field_h-self.px(22))
                command = f'precision_{value}' if index == 0 else f'speed_{value}'
                self.button(command,str(value) if index == 0 else f'{value:g}x',box,selected == value)

    def metric_cards(self, session, m, r):
        gap = self.px(8)
        values = [('Mean Tracking Error',formatted(m['mean_error'],' px'),PRIMARY),
                  ('Success <=40 px',formatted(m['historical_success'],' %',percent=True),MINT),
                  (f'Precision <={session.precision_tolerance} px',formatted(m['precision'],' %',percent=True),MINT),
                  ('Target-Loss Rate',formatted(m['loss'],' %',2,True),TEXT),
                  ('Camera Movements',str(m['movements']),SECONDARY),
                  ('Original Reward',formatted(m['reward']),MINT),
                  ('Current Agent Action',m['action'].upper(),PRIMARY),
                  ('Episode Progress',formatted(m['progress'],' %',0,True),TEXT)]
        for i,(label,value,color) in enumerate(values):
            width, height = (r.w-gap)//2,(r.h-3*gap)//4
            box = pygame.Rect(r.x+(i%2)*(width+gap),r.y+(i//2)*(height+gap),width,height)
            self.card(box)
            self.text(label,(box.x+self.px(10),box.y+self.px(9)),11,MUTED,width=box.w-self.px(20))
            self.text(value,(box.x+self.px(10),box.centery),20,color,'mono',True,width=box.w-self.px(20))
            if i==6:
                point=np.array([box.right-self.px(19),box.centery+self.px(10)])
                delta=session.actual_delta
                if np.any(delta):
                    direction=delta/np.linalg.norm(delta)
                    perpendicular=np.array([-direction[1],direction[0]])
                    end=point+direction*self.px(7)
                    pygame.draw.line(self.surface,PRIMARY,point-direction*self.px(7),end,2)
                    pygame.draw.polygon(self.surface,PRIMARY,
                                        [end,end-direction*self.px(5)+perpendicular*self.px(3),
                                         end-direction*self.px(5)-perpendicular*self.px(3)])
                else:
                    pygame.draw.circle(self.surface,ERROR if session.action else MUTED,point,self.px(3),1)

    def live_graph(self, session, m, r):
        self.card(r)
        p = self.px(10)
        self.text('Real-Time Tracking Error',(r.x+p,r.y+p),13,family='title',bold=True)
        self.text(f'{session.env.t} / {session.env.steps} steps',(r.right-p,r.y+p),11,PRIMARY,'mono',align='right')
        self.text(f'Truth error | precision {session.precision_tolerance} px | historical 40 px',
                  (r.x+p,r.y+self.px(32)),10,MUTED)
        graph = pygame.Rect(r.x+self.px(40),r.y+self.px(56),r.w-self.px(53),r.h-self.px(100))
        values=[info['error_px'] for info in session.infos[-240:]]
        maximum=max(80,max(values,default=0)*1.1)
        self.chart_grid(graph,0,maximum)
        for threshold,color in ((40,MUTED),(session.precision_tolerance,MINT)):
            y=graph.bottom-threshold/maximum*graph.h
            pygame.draw.line(self.surface,color,(graph.x,y),(graph.right,y),1)
        if len(values)>1:
            points=[(graph.x+i*graph.w/239,graph.bottom-value/maximum*graph.h) for i,value in enumerate(values)]
            pygame.draw.lines(self.surface,PRIMARY,False,points,2)
        elif not values:
            self.text('Start the demo to record live data',graph.center,11,MUTED,align='center')
        self.text('Episode Progress',(r.x+p,r.bottom-self.px(26)),11,MUTED)
        track=pygame.Rect(r.x+self.px(125),r.bottom-self.px(22),r.w-self.px(180),self.px(8))
        pygame.draw.rect(self.surface,LOWEST,track,border_radius=4)
        if m['progress']:
            pygame.draw.rect(self.surface,PRIMARY,(track.x,track.y,round(track.w*m['progress']),track.h),border_radius=4)
        self.text(formatted(m['progress'],'%',0,True),(r.right-p,r.bottom-self.px(28)),11,TEXT,'mono',align='right')

    def chart_grid(self,r,low,high):
        self.chart_bounds.append(r.copy())
        pygame.draw.rect(self.surface,LOWEST,r)
        for i in range(4):
            y=r.bottom-i*r.h/3
            pygame.draw.line(self.surface,BORDER,(r.x,y),(r.right,y))
            self.text(f'{low+(high-low)*i/3:.0f}',(r.x-self.px(5),y-self.px(6)),10,MUTED,'mono',align='right')

    def data_filters(self,data,b):
        p=self.px(10)
        source_w=self.px(190)
        self.select('source','Recorded study',data.source,[(k,'source_'+k) for k in SOURCES],
                    pygame.Rect(b.right-source_w-self.px(175),b.y,source_w,self.px(48)))
        self.select('pattern','Motion',data.pattern.title(),[(k.title(),'filter_'+k) for k in ('all','slow','fast','circular','random')],
                    pygame.Rect(b.right-self.px(165),b.y,self.px(165),self.px(48)))

    def comparison(self,data):
        b,g,u=self.layout.body,self.layout.gap,self.layout.scale
        self.text('Controller Policy Benchmark',(b.x,b.y+self.px(2)),18,family='title',bold=True)
        self.text('Actual saved measurements. Precision was not recorded: N/A.',(b.x,b.y+self.px(28)),11,MUTED)
        self.data_filters(data,b)
        top=b.y+self.px(61)
        card_h=self.px(89)
        selected={r['controller']:r for r in data.selected()}
        # Original study calls its original Q learner simply "RL".
        if 'RL' in selected: selected['Original RL']=selected['RL']
        for i,name in enumerate(MODEL_ORDER):
            box=pygame.Rect(b.x+i*(b.w+g)/4,top,(b.w-3*g)/4,card_h)
            self.card(box,border=PRIMARY if name=='Improved RL' else BORDER)
            row=selected.get(name,{})
            self.text(MODE_LABELS.get(name,name),(box.x+self.px(10),box.y+self.px(9)),13,family='title',bold=True,width=box.w-self.px(20))
            self.text(formatted(row.get('mean_error_px'),' px',2),(box.x+self.px(10),box.y+self.px(32)),20,MODEL_COLORS[i],'mono',True)
            self.text('Success '+formatted(row.get('success_rate'),'%',1,True)+' | precision N/A',
                      (box.x+self.px(10),box.bottom-self.px(22)),10,MUTED,width=box.w-self.px(20))
        table_h=self.px(163)
        charts_y=top+card_h+g
        charts_h=b.bottom-table_h-g-charts_y
        charts=[pygame.Rect(b.x,charts_y,(b.w-g)//2,charts_h),
                pygame.Rect(b.x+(b.w-g)//2+g,charts_y,(b.w-g)//2,charts_h)]
        self.bar_chart(charts[0],selected)
        self.motion_chart(charts[1],data)
        table=pygame.Rect(b.x,b.bottom-table_h,b.w,table_h)
        self.comparison_table(table,selected,data.error)

    def bar_chart(self,r,selected):
        self.card(r)
        self.text('Historical Success vs. Precision (%)',(r.x+self.px(10),r.y+self.px(9)),13,family='title',bold=True)
        self.text('Cyan: success <=40 px | precision: N/A (not recorded)',(r.x+self.px(10),r.y+self.px(31)),10,MUTED)
        graph=pygame.Rect(r.x+self.px(42),r.y+self.px(53),r.w-self.px(55),r.h-self.px(80))
        self.chart_grid(graph,0,100)
        for i,name in enumerate(MODEL_ORDER):
            row=selected.get(name,{})
            value=row.get('success_rate')
            x=graph.x+(i+.5)*graph.w/4
            if value is None:
                self.text('N/A',(x,graph.centery),10,MUTED,align='center')
            else:
                height=value*graph.h
                pygame.draw.rect(self.surface,PRIMARY,(x-self.px(14),graph.bottom-height,self.px(28),height),border_radius=3)
            self.text(('Baseline','Original','Improved','Trial')[i],(x,graph.bottom+self.px(6)),10,MUTED,align='center')

    def motion_chart(self,r,data):
        self.card(r)
        self.text('Mean Error by Target Motion (px)',(r.x+self.px(10),r.y+self.px(9)),13,family='title',bold=True)
        for i,(name,color) in enumerate(zip(MODEL_ORDER,MODEL_COLORS)):
            self.text(('Baseline','Original','Improved','Trial')[i],(r.x+self.px(12)+i*(r.w-self.px(24))/4,r.y+self.px(31)),10,color)
        graph=pygame.Rect(r.x+self.px(42),r.y+self.px(53),r.w-self.px(55),r.h-self.px(80))
        patterns=('slow','fast','circular','random')
        rows={(r['controller'],r['pattern']):r for r in data.rows}
        values=[r['mean_error_px'] for r in data.rows if r.get('mean_error_px') is not None]
        maximum=max(10,max(values,default=0)*1.15)
        self.chart_grid(graph,0,maximum)
        for name,color in zip(MODEL_ORDER,MODEL_COLORS):
            points=[]
            for i,pattern in enumerate(patterns):
                row=rows.get((name,pattern),rows.get(('RL',pattern),{}) if name=='Original RL' else {})
                value=row.get('mean_error_px')
                if value is not None:
                    point=(round(graph.x+(i+.5)*graph.w/4),round(graph.bottom-value/maximum*graph.h))
                    points.append(point)
                    pygame.draw.circle(self.surface,color,point,3)
            if len(points)>1:
                pygame.draw.lines(self.surface,color,False,points,2)
        for i,name in enumerate(patterns):
            self.text(name.title(),(graph.x+(i+.5)*graph.w/4,graph.bottom+self.px(6)),10,MUTED,align='center')

    def comparison_table(self,r,selected,error=''):
        self.card(r)
        headers=('Controller Model','Error (px)','Success 40 px','Precision','Target loss','Movements','Original reward')
        widths=(.22,.13,.14,.11,.12,.13,.15)
        x=r.x+self.px(10)
        for label,fraction in zip(headers,widths):
            self.text(label,(x,r.y+self.px(9)),11,MUTED,width=r.w*fraction-self.px(14))
            x+=r.w*fraction
        for i,name in enumerate(MODEL_ORDER):
            row=selected.get(name,{})
            y=r.y+self.px(33+i*29)
            items=(MODE_LABELS.get(name,name), formatted(row.get('mean_error_px'),decimals=2),
                   formatted(row.get('success_rate'),'%',1,True),'N/A',
                   formatted(row.get('loss_rate'),'%',3,True),formatted(row.get('camera_movements')),
                   formatted(row.get('cumulative_reward')))
            keys=(None,'mean_error_px','success_rate',None,'loss_rate','camera_movements','cumulative_reward')
            x=r.x+self.px(10)
            for j,(value,fraction,key) in enumerate(zip(items,widths,keys)):
                self.text(value,(x,y),12,MODEL_COLORS[i] if j==0 else TEXT,'body' if j==0 else 'mono',width=r.w*fraction-self.px(14))
                if key and row.get(key+'_std') is not None:
                    sd=row[key+'_std']*(100 if key.endswith('rate') else 1)
                    self.text(f'SD {sd:.2f}',(x,y+self.px(13)),10,MUTED,width=r.w*fraction-self.px(14))
                x+=r.w*fraction
        if error:
            self.text('Missing source: values shown as N/A',(r.right-self.px(10),r.y+self.px(9)),10,ERROR,align='right')

    def analytics(self,data):
        b,g=self.layout.body,self.layout.gap
        self.text('Performance Analytics',(b.x,b.y+self.px(2)),18,family='title',bold=True)
        self.text('Recorded training; no baseline or trial convergence is invented.',(b.x,b.y+self.px(28)),11,MUTED)
        self.select('source','Evaluation study',data.source,[(k,'source_'+k) for k in SOURCES],
                    pygame.Rect(b.right-self.px(445),b.y,self.px(215),self.px(48)))
        self.select('training','Training study',data.training_source,[(k,'training_'+k) for k in ('Original RL','Improved RL')],
                    pygame.Rect(b.right-self.px(215),b.y,self.px(215),self.px(48)))
        top=b.y+self.px(62)
        chart_h=round((b.bottom-top)*.55)
        for i,(metric,title) in enumerate((('mean_error_px','Training Mean Error (px)'),('cumulative_reward','Original Episode Reward'))):
            r=pygame.Rect(b.x+i*(b.w+g)/2,top,(b.w-g)//2,chart_h)
            self.training_chart(r,data,metric,title)
        lower=pygame.Rect(b.x,top+chart_h+g,(b.w-g)//2,b.bottom-top-chart_h-g)
        self.card(lower)
        improved=data.training_source=='Improved RL'
        config=data.configuration()
        self.text('Recorded Configuration & Interpretation',(lower.x+self.px(12),lower.y+self.px(12)),14,family='title',bold=True)
        episodes=max((len(v) for v in data.training.values()),default=0)
        steps=config.get('training_steps', config.get('steps'))
        text=(f"{data.training_source}: {episodes or 'N/A'} episodes per seed; {steps or 'N/A'} steps per episode. "
              f"Independent seeds: 42, 123, 456. Alpha: {config.get('alpha','N/A')}. Gamma: {config.get('gamma','N/A')}. "
              'Curves show 20-episode moving means of actual logs. These exploratory training returns are not final test results. '
              'Different training budgets prevent direct convergence claims across versions. Baseline: no training curve. '
              'Efficiency trial: reused frozen improved weights, no separate training curve.')
        self.paragraph(text,lower.inflate(-self.px(24),-self.px(24)).move(0,self.px(29)),12)
        if data.training_error:
            self.text('Training data unavailable: N/A',(lower.x+self.px(12),lower.bottom-self.px(25)),12,ERROR)
        motion=pygame.Rect(lower.right+g,lower.y,b.right-lower.right-g,lower.h)
        self.motion_chart(motion,data)

    def training_chart(self,r,data,metric,title):
        self.card(r)
        self.text(title,(r.x+self.px(10),r.y+self.px(10)),13,family='title',bold=True)
        for i,(seed,color) in enumerate(zip((42,123,456),(PRIMARY,MINT,SECONDARY))):
            self.text(f'Seed {seed}',(r.x+self.px(12)+i*self.px(90),r.y+self.px(32)),10,color)
        graph=pygame.Rect(r.x+self.px(52),r.y+self.px(56),r.w-self.px(68),r.h-self.px(85))
        series=[]
        for seed in (42,123,456):
            values=[row[metric] for row in data.training.get(seed,[]) if row.get(metric) is not None]
            if values:
                window=min(20,len(values))
                values=np.convolve(values,np.ones(window)/window,mode='valid')
            series.append(values)
        all_values=[v for values in series for v in values]
        low=min(0,min(all_values,default=0))
        high=max(10,max(all_values,default=0))
        if high<=low: high=low+10
        self.chart_grid(graph,low,high)
        for values,color in zip(series,(PRIMARY,MINT,SECONDARY)):
            if len(values)>1:
                points=[(graph.x+i*graph.w/(len(values)-1),graph.bottom-(v-low)/(high-low)*graph.h) for i,v in enumerate(values)]
                pygame.draw.lines(self.surface,color,False,points,1)
        self.text('Training episodes (20-episode smoothing)',(graph.centerx,graph.bottom+self.px(7)),10,MUTED,align='center')
        if not all_values: self.text('N/A',(graph.centerx,graph.centery),14,MUTED,align='center')

    def information(self,session,data):
        b,g=self.layout.body,self.layout.gap
        self.text('Project Information',(b.x,b.y+self.px(2)),18,family='title',bold=True)
        self.text('Virtual Pan-Tilt Camera Tracking Using Reinforcement Learning and Computer Vision',
                  (b.x,b.y+self.px(29)),12,MUTED,width=b.w)
        contents=[('Software Architecture',
                   'One 400 x 300 virtual camera moves over an 800 x 600 synthetic world. OpenCV HSV segmentation supplies detections. '
                   'The overview is for humans, not a second camera. Five actions: stay, left, right, up, down; 12 pixels per movement step. '
                   'No webcam, hardware, external dataset or pretrained policy is used.'),
                  ('Scientific Interpretation',
                   'Historical success requires detection and truth error <=40 px. Precision is separately measured at 15/20/30/40 px. '
                   'Visual dx/dy/error use the detected centre. Lost visual errors are N/A. Camera edge geometry limits achievable centring. '
                   'Smaller display rings do not change tracking accuracy or the learned policy.'),
                  ('Models & Experimental Integrity',
                   'Baseline, original Q-learning and improved Q-learning use unchanged physical actions and scoring. Improved RL remains the default. '
                   'Efficiency Trial is a disclosed movement-margin policy and was not promoted. Recorded results include all three training seeds. '
                   'Unavailable precision benchmarks and nonexistent training curves are shown as N/A.'),
                  ('Group & AI Assistance',
                   'Saif Ur Rehman - 70148404. Syed Aun Ali Kazmi - 70149156. Hafiz Muhammad Qasim - 70145793. '
                   'ChatGPT and Codex assisted substantially with architecture, code, experiments, tests and documentation. '
                   'The group remains responsible for understanding and verifying the project. See README.md and AI_ASSISTANCE.md.')]
        top=b.y+self.px(62)
        for i,(title,text) in enumerate(contents):
            box=pygame.Rect(b.x+(i%2)*(b.w+g)/2,top+(i//2)*(b.bottom-top+g)/2,
                            (b.w-g)/2,(b.bottom-top-g)/2)
            self.card(box)
            self.text(title,(box.x+self.px(14),box.y+self.px(14)),15,PRIMARY,'title',True)
            paragraph=pygame.Rect(box.x+self.px(14),box.y+self.px(45),box.w-self.px(28),box.h-self.px(55))
            self.paragraph(text,paragraph,12)

    def popup(self,key):
        selector=self.selectors[key]
        anchor=selector['rect']
        height=self.px(28)
        total=height*len(selector['options'])+self.px(4)
        y=anchor.bottom+self.px(3)
        if y+total>self.surface.get_height()-self.px(8): y=anchor.top-total-self.px(3)
        panel=pygame.Rect(anchor.x,y,anchor.w,total)
        self.card(panel,HIGH,PRIMARY)
        for i,(label,command) in enumerate(selector['options']):
            rect=pygame.Rect(panel.x+self.px(2),panel.y+self.px(2)+i*height,panel.w-self.px(4),height)
            self.button('option_'+command,label,rect)
