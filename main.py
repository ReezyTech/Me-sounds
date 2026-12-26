"""
ME SOUNDS by REEZY — Nice and Easy
ME SOUNDS — Powered by REEZY. Nice and Easy.

Install Kivy in Pydroid 3, save as main.py, then press Run.
Use Library > Browse files to add music from your phone.
Master volume controls playback. Treble and Bass are currently UI controls;
real audio equalisation is a next-stage feature.
"""
import os, json, math
from pathlib import Path
from kivy.app import App
from kivy.core.audio import SoundLoader
from kivy.graphics import Color, Ellipse, Line, Rectangle
from kivy.metrics import dp
from kivy.clock import Clock
from kivy.animation import Animation
from kivy.uix.slider import Slider
from kivy.properties import NumericProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.image import Image
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView

GOLD=(1.0,.78,.12,1); GREEN=(.55,.88,.22,1); BLACK=(.035,.045,.035,1)
PANEL=(.09,.105,.075,1); WHITE=(1,1,.88,1); MUTED=(.68,.72,.60,1)
EXTS={".mp3",".wav",".ogg",".m4a",".flac",".aac"}

def song_name(p):
    return Path(p).stem.replace("_"," ").replace("-"," ")

class Btn(Button):
    def __init__(self, **kw):
        kw.setdefault("background_normal",""); kw.setdefault("background_down","")
        kw.setdefault("background_color",PANEL); kw.setdefault("color",GOLD)
        kw.setdefault("font_size","13sp")
        super().__init__(**kw)

class RotatingCover(Image):
    """Album art with a gentle vinyl-like rotation while a track plays."""
    from kivy.properties import NumericProperty
    angle = NumericProperty(0)
    def __init__(self, **kw):
        super().__init__(**kw)
        from kivy.graphics import PushMatrix, PopMatrix, Rotate
        with self.canvas.before:
            PushMatrix()
            self.rotation = Rotate(angle=0, origin=self.center)
        with self.canvas.after:
            PopMatrix()
        self.bind(pos=self._sync_rotation, size=self._sync_rotation, angle=self._sync_rotation)
        self._spin = None
    def _sync_rotation(self, *_):
        self.rotation.origin = self.center
        self.rotation.angle = self.angle
    def start_spinning(self):
        if self._spin:
            self._spin.cancel(self)
        self._spin = Animation(angle=self.angle + 360, duration=18, t='linear')
        self._spin += Animation(angle=self.angle + 720, duration=18, t='linear')
        self._spin.repeat = True
        self._spin.start(self)
    def stop_spinning(self):
        if self._spin:
            self._spin.cancel(self)
            self._spin = None

class Knob(BoxLayout):
    value=NumericProperty(50)
    def __init__(self, title, value=50, **kw):
        super().__init__(orientation="vertical", **kw)
        self.value=value
        self.add_widget(Label(text=title,color=GREEN,size_hint_y=None,height=dp(20),font_size="11sp"))
        self.dial=__import__("kivy.uix.widget",fromlist=["Widget"]).Widget()
        self.add_widget(self.dial)
        self.dial.bind(pos=self.draw,size=self.draw)
        self.bind(value=self.draw)
        self.draw()
    def draw(self,*_):
        if not hasattr(self,"dial"): return
        c=self.dial.canvas; c.clear()
        with c:
            cx,cy=self.dial.center; r=min(self.dial.width,self.dial.height)*.34
            for i in range(41):
                a=math.radians(-135+270*i/40); ri=r*1.22; ro=r*(1.38 if i%5==0 else 1.30)
                Color(*(GREEN if i<=self.value*.4 else (.32,.36,.27,1)))
                Line(points=[cx+math.cos(a)*ri,cy+math.sin(a)*ri,cx+math.cos(a)*ro,cy+math.sin(a)*ro],width=dp(1.4))
            Color(.18,.21,.15,1); Ellipse(pos=(cx-r*1.1,cy-r*1.1),size=(r*2.2,r*2.2))
            Color(.65,.69,.55,1); Ellipse(pos=(cx-r,cy-r),size=(r*2,r*2))
            Color(.10,.12,.09,1); Ellipse(pos=(cx-r*.88,cy-r*.88),size=(r*1.76,r*1.76))
            Color(.40,.45,.34,1); Ellipse(pos=(cx-r*.78,cy-r*.78),size=(r*1.56,r*1.56))
            a=math.radians(-135+270*self.value/100)
            Color(*GOLD); Line(points=[cx,cy,cx+math.cos(a)*r*.68,cy+math.sin(a)*r*.68],width=dp(3))
            Color(*GREEN); Ellipse(pos=(cx-dp(4),cy-dp(4)),size=(dp(8),dp(8)))
    def on_touch_down(self,t):
        if self.dial.collide_point(*t.pos):
            self._last=t.y; return True
        return super().on_touch_down(t)
    def on_touch_move(self,t):
        if hasattr(self,"_last"):
            self.value=max(0,min(100,self.value+(t.y-self._last)*.8)); self._last=t.y
            return True
        return super().on_touch_move(t)
    def on_touch_up(self,t):
        if hasattr(self,"_last"): del self._last; return True
        return super().on_touch_up(t)

class MeSounds(App):
    def build(self):
        self.title="Me Sounds"; self.songs=[]; self.playlists={"My Playlist":[]}
        self.recent=[]; self.current=-1; self.sound=None
        self.datafile=os.path.join(self.user_data_dir,"library.json"); self.load_data()
        root=BoxLayout(orientation="vertical",padding=dp(8),spacing=dp(5))
        with root.canvas.before:
            Color(*BLACK); self.bg=Rectangle(pos=root.pos,size=root.size)
        root.bind(pos=lambda o,v:setattr(self.bg,"pos",v),size=lambda o,v:setattr(self.bg,"size",v))
        head=BoxLayout(size_hint_y=None,height=dp(55),spacing=dp(8))
        head.add_widget(Label(text="[b]Me[/b]",markup=True,color=GREEN,font_size="30sp",size_hint_x=None,width=dp(55)))
        brand=BoxLayout(orientation="vertical")
        brand.add_widget(Label(text="[b]ME SOUNDS[/b]",markup=True,color=GOLD,font_size="21sp",halign="left"))
        brand.add_widget(Label(text="Powered by Reezy  •  Nice and Easy",color=MUTED,font_size="11sp",halign="left"))
        head.add_widget(brand); root.add_widget(head)
        nav=BoxLayout(size_hint_y=None,height=dp(42),spacing=dp(4))
        for name,icon in [("Library","▤"),("Songs","♫"),("Artists","♟"),("Pro","★")]:
            b=Btn(text=icon+"\n"+name,font_size="12sp"); b.bind(on_release=lambda _,n=name:self.main_tab(n)); nav.add_widget(b)
        root.add_widget(nav)
        # Now-playing artwork panel: artwork sits above the track title.
        self.cover=RotatingCover(source="", allow_stretch=True, keep_ratio=True,
                         size_hint_x=.48)
        self.cover_text=Label(text="♫\nME SOUNDS", color=GOLD,
                              font_size="20sp", halign="center", valign="middle")
        self.cover_text.bind(size=lambda o,v:setattr(o,"text_size",v))
        cover_frame=BoxLayout(size_hint_y=None,height=dp(142),padding=dp(5),spacing=dp(8))
        with cover_frame.canvas.before:
            Color(*PANEL); self.cover_bg=Rectangle(pos=cover_frame.pos,size=cover_frame.size)
        cover_frame.bind(pos=lambda o,v:setattr(self.cover_bg,"pos",v),
                         size=lambda o,v:setattr(self.cover_bg,"size",v))
        cover_frame.add_widget(self.cover)
        cover_frame.add_widget(self.cover_text)
        root.add_widget(cover_frame)
        # A swipe upward over the artwork opens the lyrics panel.
        self._cover_touch_y = None
        cover_frame.bind(on_touch_down=self._lyrics_touch_down, on_touch_up=self._lyrics_touch_up)
        masterbox=BoxLayout(orientation="vertical",size_hint_y=None,height=dp(175))
        masterbox.add_widget(Label(text="MASTER VOLUME",color=GREEN,size_hint_y=None,height=dp(20),font_size="12sp"))
        self.master=Knob("MASTER",75); self.master.bind(value=self.volume_changed); masterbox.add_widget(self.master)
        root.add_widget(masterbox)
        controls=BoxLayout(size_hint_y=None,height=dp(55),spacing=dp(10))
        for label,fn in [("|◀\nBACK",self.previous),("Ⅱ / ▶\nPAUSE",self.pause),("▶|\nNEXT",self.next)]:
            b=Btn(text=label); b.bind(on_release=fn); controls.add_widget(b)
        root.add_widget(controls)
        eq=BoxLayout(size_hint_y=None,height=dp(125),spacing=dp(12))
        self.treble=Knob("TREBLE / TWEETERS",50); self.bass=Knob("BASS",50)
        eq.add_widget(self.treble); eq.add_widget(self.bass); root.add_widget(eq)
        self.now=Label(text="♫  Nothing playing yet",color=WHITE,size_hint_y=None,height=dp(27),font_size="12sp")
        root.add_widget(self.now)
        progress_row=BoxLayout(size_hint_y=None,height=dp(30),spacing=dp(6))
        self.elapsed=Label(text="0:00",color=MUTED,size_hint_x=None,width=dp(42),font_size="10sp")
        self.progress=Slider(min=0,max=100,value=0)
        self.remaining=Label(text="0:00",color=MUTED,size_hint_x=None,width=dp(42),font_size="10sp")
        self.progress.bind(on_touch_up=self.seek_track)
        progress_row.add_widget(self.elapsed); progress_row.add_widget(self.progress); progress_row.add_widget(self.remaining)
        root.add_widget(progress_row)
        lyrics_btn=Btn(text="↑  SWIPE UP FOR LYRICS",size_hint_y=None,height=dp(28),font_size="10sp")
        lyrics_btn.bind(on_release=self.show_lyrics); root.add_widget(lyrics_btn)
        Clock.schedule_interval(self.refresh_progress, .5)
        self.body=BoxLayout(orientation="vertical",spacing=dp(4)); root.add_widget(self.body)
        self.library(); return root

    def main_tab(self,n):
        {"Library":self.library,"Songs":self.songs_page,"Artists":self.artists_page,"Pro":self.pro_page}[n]()
    def library(self):
        self.body.clear_widgets()
        bar=BoxLayout(size_hint_y=None,height=dp(38),spacing=dp(2))
        for n in ["Songs","Artists","Playlists","Recently played","Browse files"]:
            b=Btn(text=n,font_size="10sp"); b.bind(on_release=lambda _,x=n:self.subtab(x)); bar.add_widget(b)
        self.body.add_widget(bar); self.songs_page(keep_bar=True)
    def subtab(self,n):
        {"Songs":lambda:self.songs_page(keep_bar=True),"Artists":self.artists_page,
         "Playlists":self.playlists_page,"Recently played":self.recent_page,"Browse files":self.browse}[n]()
    def clear_keep_bar(self):
        if len(self.body.children)>1:
            self.body.remove_widget(self.body.children[0])
    def songs_page(self,keep_bar=False):
        if keep_bar: self.clear_keep_bar()
        else: self.body.clear_widgets()
        self.list_songs(self.songs)
    def list_songs(self,items):
        if not items:
            self.body.add_widget(Label(text="No songs yet.\nLibrary → Browse files to add music.",color=MUTED))
            return
        sc=ScrollView(); grid=GridLayout(cols=1,spacing=dp(3),size_hint_y=None); grid.bind(minimum_height=grid.setter("height"))
        for p in items:
            row=BoxLayout(size_hint_y=None,height=dp(45),spacing=dp(4))
            play=Btn(text="♫  "+song_name(p),halign="left",font_size="12sp")
            play.bind(on_release=lambda _,x=p:self.play_file(x))
            dots=Btn(text="⋮\nOPTIONS",size_hint_x=None,width=dp(65),font_size="10sp")
            dots.bind(on_release=lambda _,x=p:self.song_menu(x))
            row.add_widget(play); row.add_widget(dots); grid.add_widget(row)
        sc.add_widget(grid); self.body.add_widget(sc)
    def artists_page(self):
        self.body.clear_widgets()
        artists=sorted({song_name(p).split(" - ")[0] for p in self.songs})
        self.list_songs([]) if not artists else None
        for a in artists:
            self.body.add_widget(Btn(text="♟  "+a,size_hint_y=None,height=dp(42)))
        if not artists:self.body.add_widget(Label(text="Artists appear here when songs are added.",color=MUTED))
    def playlists_page(self):
        self.body.clear_widgets()
        b=Btn(text="＋  Create playlist",size_hint_y=None,height=dp(42)); b.bind(on_release=lambda *_:self.create_playlist()); self.body.add_widget(b)
        for n,items in self.playlists.items():
            b=Btn(text=f"♫  {n}  ({len(items)} songs)",size_hint_y=None,height=dp(42))
            b.bind(on_release=lambda _,name=n:self.open_playlist(name)); self.body.add_widget(b)
    def open_playlist(self,n):
        self.body.clear_widgets(); b=Btn(text="← Playlists",size_hint_y=None,height=dp(38)); b.bind(on_release=lambda *_:self.playlists_page()); self.body.add_widget(b); self.list_songs(self.playlists[n])
    def recent_page(self):
        self.body.clear_widgets(); self.list_songs(self.recent)
    def pro_page(self):
        self.body.clear_widgets()
        self.body.add_widget(Label(text="★  ME SOUNDS PRO\n\nPremium features coming soon\n\n• Advanced equaliser\n• Custom themes\n• Sleep timer\n• More audio controls",color=GOLD))
    def browse(self):
        start="/storage/emulated/0/Music"
        if not os.path.isdir(start):start=str(Path.home())
        chooser=FileChooserListView(path=start,filters=["*.mp3","*.wav","*.ogg","*.m4a","*.flac","*.aac"],multiselect=True)
        layout=BoxLayout(orientation="vertical",spacing=dp(5),padding=dp(5)); layout.add_widget(chooser)
        pop=Popup(title="Browse music on your phone",content=layout,size_hint=(.95,.9))
        buttons=BoxLayout(size_hint_y=None,height=dp(43),spacing=dp(5))
        cancel=Btn(text="CANCEL"); cancel.bind(on_release=pop.dismiss); buttons.add_widget(cancel)
        add=Btn(text="ADD SELECTED"); 
        def addfiles(*_):
            for p in chooser.selection:
                if os.path.isfile(p) and Path(p).suffix.lower() in EXTS and p not in self.songs:self.songs.append(p)
            self.save_data(); pop.dismiss(); self.library()
        add.bind(on_release=addfiles); buttons.add_widget(add); layout.add_widget(buttons); pop.open()
    def song_menu(self,p):
        box=BoxLayout(orientation="vertical",padding=dp(7),spacing=dp(4)); pop=Popup(title=song_name(p),content=box,size_hint=(.82,.4))
        for text,fn in [("▶  Play",lambda:self.play_file(p)),("⏭  Play next",lambda:self.queue(p)),("＋  Add to playlist",lambda:self.add_playlist(p))]:
            b=Btn(text=text,size_hint_y=None,height=dp(43)); b.bind(on_release=lambda _,f=fn:(pop.dismiss(),f())); box.add_widget(b)
        pop.open()
    def create_playlist(self):
        self.playlists.setdefault("My Playlist",[]); self.save_data(); self.playlists_page()
    def add_playlist(self,p):
        self.playlists.setdefault("My Playlist",[])
        if p not in self.playlists["My Playlist"]:self.playlists["My Playlist"].append(p)
        self.save_data(); self.notice("Added to My Playlist")
    def queue(self,p):
        if p not in self.songs:self.songs.append(p)
        if self.current>=0:self.songs.insert(self.current+1,p)
        self.save_data(); self.notice("Queued to play next")
    def play_file(self,p):
        if self.sound:self.sound.stop()
        self.sound=SoundLoader.load(p)
        if not self.sound:self.notice("Could not open this audio file."); return
        self.current=self.songs.index(p) if p in self.songs else -1
        self.sound.volume=self.master.value/100; self.sound.play(); self.cover.start_spinning()
        self.now.text="♫  "+song_name(p); self.update_cover(p); self.recent=[p]+[x for x in self.recent if x!=p]; self.save_data()
    def update_cover(self, path):
        """Show embedded artwork when available, otherwise nearby cover files."""
        self.cover.stop_spinning()
        self.cover.source = ""
        self.cover_text.text = "♫\n" + song_name(path)
        folder = os.path.dirname(path)
        stem = Path(path).stem
        candidates = []
        for name in ("cover", "folder", "album", "front", stem):
            for ext in (".jpg", ".jpeg", ".png", ".webp"):
                candidates.append(os.path.join(folder, name + ext))
        artwork = next((x for x in candidates if os.path.isfile(x)), None)

        # Optional embedded artwork support. Install mutagen in Pydroid 3 for this.
        if artwork is None:
            try:
                from mutagen.id3 import ID3
                from mutagen.mp4 import MP4
                audio = None
                try:
                    tags = ID3(path)
                    pics = tags.getall("APIC")
                    if pics:
                        audio = pics[0].data
                except Exception:
                    try:
                        tags = MP4(path)
                        covers = tags.tags.get("covr", []) if tags.tags else []
                        if covers:
                            audio = bytes(covers[0])
                    except Exception:
                        pass
                if audio:
                    cache = os.path.join(self.user_data_dir, "current_cover.jpg")
                    with open(cache, "wb") as f:
                        f.write(audio)
                    artwork = cache
            except Exception:
                pass
        if artwork:
            self.cover.source = artwork
            self.cover.reload()
            self.cover.start_spinning()
            self.cover_text.text = song_name(path)

    def _lyrics_touch_down(self, widget, touch):
        if widget.collide_point(*touch.pos):
            self._cover_touch_y = touch.y
        return False

    def _lyrics_touch_up(self, widget, touch):
        if self._cover_touch_y is not None:
            delta = touch.y - self._cover_touch_y
            self._cover_touch_y = None
            if delta > dp(35):
                self.show_lyrics()
        return False

    def show_lyrics(self, *_):
        path = self.songs[self.current] if 0 <= self.current < len(self.songs) else None
        lyrics = "No lyrics loaded for this song yet.\n\nAdd a matching .lrc file next to your music file to display synced lyrics."
        if path:
            lrc = str(Path(path).with_suffix('.lrc'))
            if os.path.isfile(lrc):
                try:
                    with open(lrc, encoding='utf-8') as f:
                        lyrics = f.read()
                except Exception:
                    pass
        content = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8))
        label = Label(text=lyrics, color=WHITE, halign='center', valign='top')
        label.bind(size=lambda o, v: setattr(o, 'text_size', v))
        scroll = ScrollView(); scroll.add_widget(label); content.add_widget(scroll)
        close = Btn(text='CLOSE', size_hint_y=None, height=dp(42)); content.add_widget(close)
        pop = Popup(title='♫  LYRICS', content=content, size_hint=(.92, .78))
        close.bind(on_release=pop.dismiss); pop.open()

    def refresh_progress(self, *_):
        if not self.sound:
            return
        try:
            duration = float(self.sound.length or 0)
            position = float(self.sound.get_pos() or 0)
            if duration > 0:
                self.progress.max = duration
                self.progress.value = min(position, duration)
                self.elapsed.text = self.format_time(position)
                self.remaining.text = self.format_time(duration)
        except Exception:
            pass

    def format_time(self, seconds):
        seconds = max(0, int(seconds))
        return f"{seconds // 60}:{seconds % 60:02d}"

    def seek_track(self, slider, touch):
        if slider.collide_point(*touch.pos) and self.sound:
            try:
                self.sound.seek(slider.value)
            except Exception:
                pass

    def volume_changed(self,_,v):
        if self.sound:self.sound.volume=v/100
    def pause(self,*_):
        if not self.sound:
            if self.songs:self.play_file(self.songs[0])
            else:self.notice("Add songs using Browse files first.")
        elif self.sound.state=="play":self.sound.stop(); self.cover.stop_spinning()
        else:self.sound.play(); self.cover.start_spinning()
    def next(self,*_):
        if self.songs:self.play_file(self.songs[(self.current+1)%len(self.songs)])
        else:self.notice("Your song list is empty.")
    def previous(self,*_):
        if self.songs:self.play_file(self.songs[(self.current-1)%len(self.songs)])
        else:self.notice("Your song list is empty.")
    def notice(self,msg):
        pop=Popup(title="ME SOUNDS",content=Label(text=msg,color=WHITE),size_hint=(.8,.22)); pop.open()
        from kivy.clock import Clock
        Clock.schedule_once(lambda *_:pop.dismiss(),1.6)
    def load_data(self):
        try:
            d=json.load(open(self.datafile,encoding="utf-8"))
            self.songs=[p for p in d.get("songs",[]) if os.path.isfile(p)]
            self.playlists=d.get("playlists",{"My Playlist":[]}); self.recent=[p for p in d.get("recent",[]) if os.path.isfile(p)]
        except Exception:pass
    def save_data(self):
        try:
            os.makedirs(os.path.dirname(self.datafile),exist_ok=True)
            json.dump({"songs":self.songs,"playlists":self.playlists,"recent":self.recent},open(self.datafile,"w",encoding="utf-8"),indent=2)
        except Exception:pass

if __name__=="__main__":
    MeSounds().run()
