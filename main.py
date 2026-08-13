import os
import sys
import json
import time
import random
from datetime import timedelta
from tkinter import filedialog, messagebox
import pygame
import customtkinter as ctk
from mutagen import File
from PIL import Image, ImageTk

# Настройка темы
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

# ------------------------------------------------------------
# Класс выбора настроения
# ------------------------------------------------------------
class MoodSelector:
    MOODS = {
        " Веселое": {"color": "#FFD700", "icon": "😊", "description": "Энергичная, позитивная музыка"},
        " Спокойное": {"color": "#87CEEB", "icon": "😌", "description": "Расслабляющая, медитативная музыка"},
        " Грустное": {"color": "#9370DB", "icon": "😢", "description": "Меланхоличная, лирическая музыка"},
        " Энергичное": {"color": "#FF6347", "icon": "⚡", "description": "Быстрая, драйвовая музыка"},
        " Мечтательное": {"color": "#FFB6C1", "icon": "💭", "description": "Воздушная, романтичная музыка"},
        " Нейтральное": {"color": "#A9A9A9", "icon": "🎵", "description": "Без определенного настроения"}
    }
    
    @staticmethod
    def show_mood_dialog(parent, song_info):
        dialog = ctk.CTkToplevel(parent)
        dialog.title("Выберите настроение")
        dialog.geometry("500x400")
        dialog.transient(parent)
        dialog.grab_set()
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (500 // 2)
        y = (dialog.winfo_screenheight() // 2) - (400 // 2)
        dialog.geometry(f'500x400+{x}+{y}')
        
        ctk.CTkLabel(dialog, text="Какое настроение у этого трека?",
                     font=ctk.CTkFont(size=20, weight="bold")).pack(pady=20)
        
        song_frame = ctk.CTkFrame(dialog)
        song_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(song_frame, text=f"Трек: {song_info['title']}",
                     font=ctk.CTkFont(size=14)).pack(anchor="w", padx=10, pady=2)
        ctk.CTkLabel(song_frame, text=f"Исполнитель: {song_info['artist']}",
                     font=ctk.CTkFont(size=12)).pack(anchor="w", padx=10, pady=2)
        
        mood_frame = ctk.CTkScrollableFrame(dialog)
        mood_frame.pack(fill="both", expand=True, padx=20, pady=10)
        selected_mood = ctk.StringVar(value="🎵 Нейтральное")
        
        def select_mood(mood_name):
            selected_mood.set(mood_name)
            song_info['mood'] = mood_name
            dialog.destroy()
        
        for mood_name, mood_data in MoodSelector.MOODS.items():
            btn = ctk.CTkButton(mood_frame, text=f"{mood_data['icon']} {mood_name}",
                                fg_color=mood_data['color'], text_color="black",
                                height=40, command=lambda m=mood_name: select_mood(m))
            btn.pack(fill="x", pady=5)
            ctk.CTkLabel(mood_frame, text=mood_data['description'],
                         font=ctk.CTkFont(size=11), text_color="gray").pack(pady=(0,10))
        
        ctk.CTkButton(dialog, text="Отмена", command=dialog.destroy,
                      fg_color="transparent", border_width=2).pack(pady=10)
        dialog.wait_window()
        return selected_mood.get()

# ------------------------------------------------------------
# Класс управления плейлистами
# ------------------------------------------------------------
class PlaylistManager:
    def __init__(self):
        self.playlists = {}
        self.current_playlist_name = "Все треки"
        self.load_playlists()
    
    def create_playlist(self, name):
        if name and name not in self.playlists:
            self.playlists[name] = {
                'name': name,
                'songs': [],
                'created': time.strftime("%Y-%m-%d %H:%M"),
                'song_count': 0
            }
            self.save_playlists()
            return True
        return False
    
    def delete_playlist(self, name):
        if name in self.playlists and name not in ("Все треки", "Любимые треки"):
            del self.playlists[name]
            self.save_playlists()
            return True
        return False
    
    def add_to_playlist(self, playlist_name, song):
        if playlist_name in self.playlists:
            if not any(s['path'] == song['path'] for s in self.playlists[playlist_name]['songs']):
                self.playlists[playlist_name]['songs'].append(song.copy())
                self.playlists[playlist_name]['song_count'] = len(self.playlists[playlist_name]['songs'])
                self.save_playlists()
                return True
        return False
    
    def remove_from_playlist(self, playlist_name, song_path):
        if playlist_name in self.playlists:
            self.playlists[playlist_name]['songs'] = [
                s for s in self.playlists[playlist_name]['songs'] if s['path'] != song_path
            ]
            self.playlists[playlist_name]['song_count'] = len(self.playlists[playlist_name]['songs'])
            self.save_playlists()
            return True
        return False
    
    def get_playlist_songs(self, playlist_name):
        return self.playlists.get(playlist_name, {}).get('songs', [])
    
    def save_playlists(self):
        try:
            with open("playlists.json", "w", encoding="utf-8") as f:
                json.dump(self.playlists, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Ошибка сохранения плейлистов: {e}")
    
    def load_playlists(self):
        try:
            if os.path.exists("playlists.json"):
                with open("playlists.json", "r", encoding="utf-8") as f:
                    self.playlists = json.load(f)
        except Exception as e:
            print(f"Ошибка загрузки плейлистов: {e}")
            self.playlists = {}

# ------------------------------------------------------------
# Главный класс плеера
# ------------------------------------------------------------
class MusicPlayer:
    def __init__(self):
        self.root = ctk.CTk()
        self.root.title("Music Player")
        self.root.geometry("1400x900")
        self.root.minsize(1200, 700)
        self.root.iconbitmap("icon.ico")
        
        
        # Звук
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=4096)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось инициализировать звук: {e}")
        
        # Состояния
        self.current_playlist = []      # все треки
        self.original_playlist = []     # исходный порядок для выключения shuffle
        self.current_song_index = 0
        self.is_playing = False
        self.is_paused = False
        self.volume = 0.7
        self.favorites = []
        self.is_seeking = False          # флаг перетаскивания ползунка
        self.track_start_time = 0
        self.track_offset = 0
        
        # Режимы воспроизведения
        self.shuffle_mode = False        # перемешивание
        self.repeat_mode = False         # повтор трека
        
        # Фильтр по настроению
        self.current_mood_filter = "Все"
        self.filtered_playlist = []
        
        # Плейлисты
        self.playlist_manager = PlaylistManager()
        
        # Загрузка данных
        self.load_data()
        
        # Интерфейс
        self.setup_ui()
        
        # Автоматическое отображение всех треков при запуске
        self.show_all_songs()
        
        # Обновление прогресса
        self.update_progress()
    
    # --------------------------------------------------------
    # Построение интерфейса
    # --------------------------------------------------------
    def setup_ui(self):
        self.main_container = ctk.CTkFrame(self.root)
        self.main_container.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.create_top_bar()
        self.content_frame = ctk.CTkFrame(self.main_container)
        self.content_frame.pack(fill="both", expand=True, pady=(10, 0))
        
        self.create_left_panel()
        self.create_center_panel()
        self.create_right_panel()
        self.create_bottom_bar()
    
    def create_top_bar(self):
        """Верхняя панель – только поиск"""
        top_bar = ctk.CTkFrame(self.main_container, height=60, corner_radius=10)
        top_bar.pack(fill="x", pady=(0, 10))
        top_bar.pack_propagate(False)
        
        search_frame = ctk.CTkFrame(top_bar, fg_color="transparent")
        search_frame.pack(fill="x", expand=True, padx=20)
        
        self.search_entry = ctk.CTkEntry(search_frame, placeholder_text="Что хочешь послушать?",
                                         height=40, corner_radius=20)
        self.search_entry.pack(fill="x", expand=True, side="left")
        self.search_entry.bind("<Return>", self.search_songs)
        
        self.search_btn = ctk.CTkButton(search_frame, text="🔍", width=40, height=40,
                                        corner_radius=20, command=self.search_songs)
        self.search_btn.pack(side="right", padx=(5, 0))
    
    def create_left_panel(self):
        """Левая панель: библиотека, плейлисты, фильтры настроений"""
        left_panel = ctk.CTkFrame(self.content_frame, width=300, corner_radius=10)
        left_panel.pack(side="left", fill="y", padx=(0, 10))
        left_panel.pack_propagate(False)
        
        ctk.CTkLabel(left_panel, text="Твоя библиотека",
                     font=ctk.CTkFont(size=20, weight="bold")).pack(pady=20)
        
        for text, cmd in [("🎵 Все треки", self.show_all_songs),
                          ("❤️ Любимые треки", self.show_favorites),
                          ("📁 Локальные файлы", self.load_local_files)]:
            btn = ctk.CTkButton(left_panel, text=text, command=cmd,
                                height=40, corner_radius=10, anchor="w")
            btn.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkFrame(left_panel, height=2, fg_color="gray").pack(fill="x", padx=10, pady=15)
        
        # Плейлисты
        header = ctk.CTkFrame(left_panel, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(header, text="📋 Плейлисты", font=ctk.CTkFont(size=16, weight="bold")).pack(side="left")
        ctk.CTkButton(header, text="➕", width=30, height=30, corner_radius=15,
                      command=self.create_playlist_dialog).pack(side="right")
        
        self.playlists_frame = ctk.CTkScrollableFrame(left_panel, height=200)
        self.playlists_frame.pack(fill="both", expand=True, padx=10, pady=5)
        self.update_playlists_display()
        
        ctk.CTkFrame(left_panel, height=2, fg_color="gray").pack(fill="x", padx=10, pady=15)
        
        # Фильтр по настроению
        ctk.CTkLabel(left_panel, text="🎭 Фильтр по настроению",
                     font=ctk.CTkFont(size=16, weight="bold")).pack(pady=10)
        
        self.all_moods_btn = ctk.CTkButton(left_panel, text="🎵 Все настроения",
                                           command=lambda: self.filter_by_mood("Все"),
                                           height=35, fg_color="#1DB954")
        self.all_moods_btn.pack(fill="x", padx=10, pady=5)
        
        self.mood_buttons_frame = ctk.CTkFrame(left_panel, fg_color="transparent")
        self.mood_buttons_frame.pack(fill="x", padx=10, pady=5)
        self.mood_buttons = {}
        for mood_name, mood_data in MoodSelector.MOODS.items():
            btn = ctk.CTkButton(self.mood_buttons_frame,
                                text=f"{mood_data['icon']} {mood_name}",
                                fg_color=mood_data['color'], text_color="black",
                                height=35, command=lambda m=mood_name: self.filter_by_mood(m))
            btn.pack(fill="x", pady=2)
            self.mood_buttons[mood_name] = btn
        
        # Статистика
        self.mood_stats_frame = ctk.CTkFrame(left_panel)
        self.mood_stats_frame.pack(fill="x", padx=10, pady=15)
        ctk.CTkLabel(self.mood_stats_frame, text="Статистика настроений",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(pady=5)
        self.mood_stats_text = ctk.CTkLabel(self.mood_stats_frame, text="Загрузите треки",
                                            font=ctk.CTkFont(size=12), justify="left")
        self.mood_stats_text.pack(pady=5)
    
    def create_center_panel(self):
        """Центральная панель – список треков"""
        center_panel = ctk.CTkFrame(self.content_frame, corner_radius=10)
        center_panel.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        header_frame = ctk.CTkFrame(center_panel, height=80, fg_color="transparent")
        header_frame.pack(fill="x", padx=20, pady=10)
        
        self.playlist_title = ctk.CTkLabel(header_frame, text="Все треки",
                                           font=ctk.CTkFont(size=24, weight="bold"))
        self.playlist_title.pack(side="left")
        self.filter_indicator = ctk.CTkLabel(header_frame, text="", font=ctk.CTkFont(size=14),
                                             text_color="#1DB954")
        self.filter_indicator.pack(side="left", padx=20)
        self.song_count_label = ctk.CTkLabel(header_frame, text="0 треков",
                                             font=ctk.CTkFont(size=14), text_color="gray")
        self.song_count_label.pack(side="right")
        
        # Кнопки управления плейлистом
        self.playlist_controls = ctk.CTkFrame(header_frame, fg_color="transparent")
        self.playlist_controls.pack(side="right", padx=10)
        self.add_to_playlist_btn = ctk.CTkButton(self.playlist_controls, text="➕ В плейлист",
                                                 command=self.show_add_to_playlist_dialog,
                                                 height=35, width=100)
        self.add_to_playlist_btn.pack(side="left", padx=2)
        self.remove_from_playlist_btn = ctk.CTkButton(self.playlist_controls, text="❌ Из плейлиста",
                                                      command=self.remove_from_current_playlist,
                                                      height=35, width=100, fg_color="transparent",
                                                      border_width=2)
        self.remove_from_playlist_btn.pack(side="left", padx=2)
        
        # Таблица треков
        self.tracks_frame = ctk.CTkScrollableFrame(center_panel)
        self.tracks_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        headers_frame = ctk.CTkFrame(self.tracks_frame, height=40, fg_color="transparent")
        headers_frame.pack(fill="x", pady=(0, 10))
        headers = ["#", "Настроение", "Название", "Исполнитель", "Альбом", "Длительность", ""]
        widths = [40, 80, 200, 150, 150, 80, 80]
        for h, w in zip(headers, widths):
            ctk.CTkLabel(headers_frame, text=h, width=w,
                         font=ctk.CTkFont(size=12, weight="bold")).pack(side="left", padx=2)
        
        self.tracks_container = ctk.CTkFrame(self.tracks_frame, fg_color="transparent")
        self.tracks_container.pack(fill="both", expand=True)
    
    def create_right_panel(self):
        """Правая панель – информация о треке"""
        right_panel = ctk.CTkFrame(self.content_frame, width=300, corner_radius=10)
        right_panel.pack(side="left", fill="y")
        right_panel.pack_propagate(False)
        
        self.album_art_frame = ctk.CTkFrame(right_panel, width=250, height=250,
                                            corner_radius=10, fg_color="#282828")
        self.album_art_frame.pack(pady=20, padx=20)
        self.album_art_frame.pack_propagate(False)
        self.album_art_label = ctk.CTkLabel(self.album_art_frame, text="🎵", font=ctk.CTkFont(size=100))
        self.album_art_label.pack(expand=True)
        
        info_frame = ctk.CTkFrame(right_panel, fg_color="transparent")
        info_frame.pack(fill="x", padx=20, pady=10)
        self.song_title_label = ctk.CTkLabel(info_frame, text="Не выбрано",
                                             font=ctk.CTkFont(size=18, weight="bold"), wraplength=250)
        self.song_title_label.pack(pady=5)
        self.artist_label = ctk.CTkLabel(info_frame, text="Неизвестный исполнитель", font=ctk.CTkFont(size=14))
        self.artist_label.pack(pady=2)
        self.album_label = ctk.CTkLabel(info_frame, text="Неизвестный альбом", font=ctk.CTkFont(size=12))
        self.album_label.pack(pady=2)
        
        self.current_mood_frame = ctk.CTkFrame(info_frame, height=30, corner_radius=15)
        self.current_mood_frame.pack(fill="x", pady=10)
        self.current_mood_label = ctk.CTkLabel(self.current_mood_frame, text="🎵 Настроение не указано",
                                               font=ctk.CTkFont(size=12))
        self.current_mood_label.pack(expand=True)
        
        self.favorite_btn = ctk.CTkButton(right_panel, text="❤️ Добавить в избранное",
                                          command=self.toggle_favorite, height=40, corner_radius=20)
        self.favorite_btn.pack(pady=5, padx=20)
        self.change_mood_btn = ctk.CTkButton(right_panel, text="🎭 Изменить настроение",
                                             command=self.change_current_song_mood, height=40,
                                             corner_radius=20, fg_color="transparent", border_width=2)
        self.change_mood_btn.pack(pady=5, padx=20)
        self.add_to_playlist_right_btn = ctk.CTkButton(right_panel, text="📋 Добавить в плейлист",
                                                       command=self.show_add_to_playlist_dialog,
                                                       height=40, corner_radius=20,
                                                       fg_color="transparent", border_width=2)
        self.add_to_playlist_right_btn.pack(pady=5, padx=20)
    
    def create_bottom_bar(self):
        """Нижняя панель: управление, ползунок, громкость"""
        bottom_bar = ctk.CTkFrame(self.root, height=120, corner_radius=10)
        bottom_bar.pack(fill="x", padx=10, pady=(0, 10))
        bottom_bar.pack_propagate(False)
        
        # Информация о текущем треке
        info_frame = ctk.CTkFrame(bottom_bar, width=300, fg_color="transparent")
        info_frame.pack(side="left", fill="y", padx=20)
        info_frame.pack_propagate(False)
        self.current_song_label = ctk.CTkLabel(info_frame, text="Ничего не играет",
                                               font=ctk.CTkFont(size=14, weight="bold"))
        self.current_song_label.pack(anchor="w")
        self.current_artist_label = ctk.CTkLabel(info_frame, text="Выберите трек",
                                                 font=ctk.CTkFont(size=12))
        self.current_artist_label.pack(anchor="w")
        self.current_song_mood_indicator = ctk.CTkLabel(info_frame, text="", font=ctk.CTkFont(size=12))
        self.current_song_mood_indicator.pack(anchor="w")
        
        # Кнопки управления
        controls_frame = ctk.CTkFrame(bottom_bar, fg_color="transparent")
        controls_frame.pack(side="left", expand=True)
        btn_frame = ctk.CTkFrame(controls_frame, fg_color="transparent")
        btn_frame.pack()
        
        # Кнопка Shuffle
        self.shuffle_btn = ctk.CTkButton(btn_frame, text="🔀", width=40, height=40, corner_radius=40,
                                         command=self.toggle_shuffle, fg_color="transparent", hover_color="#404040")
        self.shuffle_btn.pack(side="left", padx=5)
        
        self.prev_btn = ctk.CTkButton(btn_frame, text="⏮", width=40, height=40, corner_radius=20,
                                      command=self.play_previous, fg_color="transparent", hover_color="#404040")
        self.prev_btn.pack(side="left", padx=5)
        self.play_btn = ctk.CTkButton(btn_frame, text="▶", width=50, height=50, corner_radius=25,
                                      command=self.toggle_play, font=ctk.CTkFont(size=20),
                                      fg_color="#1DB954", hover_color="#1aa34a")
        self.play_btn.pack(side="left", padx=5)
        self.next_btn = ctk.CTkButton(btn_frame, text="⏭", width=40, height=40, corner_radius=20,
                                      command=self.play_next, fg_color="transparent", hover_color="#404040")
        self.next_btn.pack(side="left", padx=5)
        
        # Кнопка Repeat
        self.repeat_btn = ctk.CTkButton(btn_frame, text="🔁", width=40, height=40, corner_radius=20,
                                        command=self.toggle_repeat, fg_color="transparent", hover_color="#404040")
        self.repeat_btn.pack(side="left", padx=5)
        
        # Прогресс-бар
        progress_frame = ctk.CTkFrame(controls_frame, fg_color="transparent")
        progress_frame.pack(fill="x", pady=10)
        self.current_time_label = ctk.CTkLabel(progress_frame, text="0:00", width=40)
        self.current_time_label.pack(side="left", padx=5)
        
        self.progress_bar = ctk.CTkSlider(progress_frame, from_=0, to=1, width=400,
                                          command=self.on_progress_bar_drag,
                                          button_length=15, button_color="#1DB954",
                                          progress_color="#1DB954", fg_color="#404040")
        self.progress_bar.pack(side="left", padx=10, fill="x", expand=True)
        self.progress_bar.set(0)
        self.progress_bar.bind("<Button-1>", self.on_progress_bar_click)
        self.progress_bar.bind("<ButtonRelease-1>", self.on_progress_bar_release)
        
        self.total_time_label = ctk.CTkLabel(progress_frame, text="0:00", width=40)
        self.total_time_label.pack(side="left", padx=5)
        
        # Громкость
        vol_frame = ctk.CTkFrame(bottom_bar, width=200, fg_color="transparent")
        vol_frame.pack(side="right", padx=20)
        ctk.CTkLabel(vol_frame, text="🔊").pack(side="left", padx=5)
        self.volume_slider = ctk.CTkSlider(vol_frame, from_=0, to=1, command=self.change_volume,
                                           button_color="#1DB954", progress_color="#1DB954")
        self.volume_slider.pack(side="left", fill="x", expand=True)
        self.volume_slider.set(self.volume)
    
    # --------------------------------------------------------
    # Методы перемотки (исправленные)
    # --------------------------------------------------------
    def on_progress_bar_click(self, event):
        self.is_seeking = True
        x = event.x
        width = event.widget.winfo_width()
        if width > 0:
            value = max(0, min(1, x / width))
            self.progress_bar.set(value)
            if self.filtered_playlist and self.current_song_index < len(self.filtered_playlist):
                song = self.filtered_playlist[self.current_song_index]
                if song['duration'] > 0:
                    new_pos = value * song['duration']
                    self.current_time_label.configure(text=str(timedelta(seconds=int(new_pos)))[2:7])
    
    def on_progress_bar_drag(self, value):
        self.is_seeking = True
        if self.filtered_playlist and self.current_song_index < len(self.filtered_playlist):
            song = self.filtered_playlist[self.current_song_index]
            if song['duration'] > 0:
                new_pos = value * song['duration']
                self.current_time_label.configure(text=str(timedelta(seconds=int(new_pos)))[2:7])
    
    def on_progress_bar_release(self, event):
        if self.is_seeking and self.filtered_playlist and self.current_song_index < len(self.filtered_playlist):
            song = self.filtered_playlist[self.current_song_index]
            value = self.progress_bar.get()

            if song['duration'] > 0:
                new_pos_sec = value * song['duration']
                try:
                    pygame.mixer.music.stop()
                    pygame.mixer.music.load(song['path'])
                    pygame.mixer.music.set_volume(self.volume)
                    pygame.mixer.music.play(start=new_pos_sec)

                    self.is_playing = True
                    self.is_paused = False
                    self.play_btn.configure(text="⏸")

                    # 🔥 ГЛАВНОЕ ИСПРАВЛЕНИЕ
                    self.track_offset = new_pos_sec
                    self.track_start_time = time.time()

                    self.progress_bar.set(value)
                    self.current_time_label.configure(
                        text=str(timedelta(seconds=int(new_pos_sec)))[2:7]
                    )

                except Exception as e:
                    print(f"Ошибка перемотки: {e}")

        self.is_seeking = False
    
    def reset_after_seek(self):
        self.after_seek = False
        # Не сбрасываем force_update здесь, он сбросится сам через счётчик
    
    def update_progress(self):
        if self.is_playing and not self.is_paused and not self.is_seeking:

            if self.filtered_playlist and self.current_song_index < len(self.filtered_playlist):
                song = self.filtered_playlist[self.current_song_index]

                if song['duration'] > 0:
                    # 🔥 НОРМАЛЬНОЕ ВРЕМЯ (без get_pos)
                    current_time = (time.time() - self.track_start_time) + self.track_offset

                    # Ограничение
                    if current_time > song['duration']:
                        current_time = song['duration']

                    progress = current_time / song['duration']
                    progress = max(0, min(1, progress))

                    self.progress_bar.set(progress)
                    self.current_time_label.configure(
                        text=str(timedelta(seconds=int(current_time)))[2:7]
                    )

                    # конец трека
                    if current_time >= song['duration']:
                        if self.repeat_mode:
                            self.play_song(self.current_song_index)
                        else:
                            self.play_next()

        self.root.after(100, self.update_progress)
        
    # --------------------------------------------------------
    # Воспроизведение
    # --------------------------------------------------------
    def play_song(self, index):
        if not self.filtered_playlist:
            return
        
        if self.shuffle_mode and self.original_playlist:
            if index < len(self.filtered_playlist):
                self.current_song_index = index
        else:
            self.current_song_index = index
        
        if self.current_song_index >= len(self.filtered_playlist):
            self.current_song_index = 0
        
        song = self.filtered_playlist[self.current_song_index]
        try:
            if os.path.exists(song['path']):
                pygame.mixer.music.load(song['path'])
                pygame.mixer.music.set_volume(self.volume)
                pygame.mixer.music.play()
                self.track_start_time = time.time()
                self.track_offset = 0
                self.progress_bar.set(0)
                self.current_time_label.configure(text="0:00")
                self.is_playing = True
                self.is_paused = False
                self.play_btn.configure(text="⏸")
                self.is_seeking = False
                self.force_update = False
                self.force_update_counter = 0
                self.after_seek = False
                self.seek_target = None
                self.update_current_song_info(song)
                self.update_song_info_panel(song)
                if song['duration']:
                    self.total_time_label.configure(text=str(timedelta(seconds=song['duration']))[2:7])
            else:
                messagebox.showerror("Ошибка", f"Файл не найден:\n{song['path']}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось воспроизвести: {e}")
    
    def toggle_play(self):
        if not self.filtered_playlist:
            return
        if self.is_playing and not self.is_paused:
            pygame.mixer.music.pause()
            self.is_paused = True
            self.play_btn.configure(text="▶")
        elif self.is_paused:
            pygame.mixer.music.unpause()
            self.is_paused = False
            self.play_btn.configure(text="⏸")
        else:
            self.play_song(self.current_song_index)
    
    def play_next(self):
        if not self.filtered_playlist:
            return
        
        if self.shuffle_mode:
            if len(self.filtered_playlist) > 1:
                new_index = random.randint(0, len(self.filtered_playlist) - 1)
                while new_index == self.current_song_index:
                    new_index = random.randint(0, len(self.filtered_playlist) - 1)
                self.play_song(new_index)
            else:
                self.play_song(0)
        else:
            next_index = (self.current_song_index + 1) % len(self.filtered_playlist)
            self.play_song(next_index)
    
    def play_previous(self):
        if not self.filtered_playlist:
            return
        
        if self.shuffle_mode:
            if len(self.filtered_playlist) > 1:
                new_index = random.randint(0, len(self.filtered_playlist) - 1)
                while new_index == self.current_song_index:
                    new_index = random.randint(0, len(self.filtered_playlist) - 1)
                self.play_song(new_index)
            else:
                self.play_song(0)
        else:
            prev_index = (self.current_song_index - 1) % len(self.filtered_playlist)
            self.play_song(prev_index)
    
    def toggle_shuffle(self):
        self.shuffle_mode = not self.shuffle_mode
        
        if self.shuffle_mode:
            self.original_playlist = self.filtered_playlist.copy()
            shuffled = self.filtered_playlist.copy()
            random.shuffle(shuffled)
            self.filtered_playlist = shuffled
            
            current_song = None
            if self.current_song_index < len(self.original_playlist):
                current_song = self.original_playlist[self.current_song_index]
            if current_song:
                for i, s in enumerate(self.filtered_playlist):
                    if s['path'] == current_song['path']:
                        self.current_song_index = i
                        break
            
            self.shuffle_btn.configure(fg_color="#1DB954", hover_color="#1aa34a")
        else:
            if self.original_playlist:
                current_song = self.filtered_playlist[self.current_song_index] if self.current_song_index < len(self.filtered_playlist) else None
                self.filtered_playlist = self.original_playlist.copy()
                if current_song:
                    for i, s in enumerate(self.filtered_playlist):
                        if s['path'] == current_song['path']:
                            self.current_song_index = i
                            break
            self.shuffle_btn.configure(fg_color="transparent", hover_color="#404040")
        
        self.display_playlist(self.filtered_playlist)
        self.song_count_label.configure(text=f"{len(self.filtered_playlist)} треков")
    
    def toggle_repeat(self):
        self.repeat_mode = not self.repeat_mode
        if self.repeat_mode:
            self.repeat_btn.configure(fg_color="#1DB954", hover_color="#1aa34a")
        else:
            self.repeat_btn.configure(fg_color="transparent", hover_color="#404040")
    
    def update_current_song_info(self, song):
        self.current_song_label.configure(text=song['title'])
        self.current_artist_label.configure(text=song['artist'])
        mood_icon = song.get('mood', "🎵")[:2]
        self.current_song_mood_indicator.configure(text=f"{mood_icon} {song.get('mood', 'Без настроения')}")
    
    def update_song_info_panel(self, song):
        self.song_title_label.configure(text=song['title'])
        self.artist_label.configure(text=song['artist'])
        self.album_label.configure(text=song['album'])
        mood = song.get('mood', "🎵 Нейтральное")
        mood_data = MoodSelector.MOODS.get(mood, {"color": "#A9A9A9", "icon": "🎵"})
        self.current_mood_frame.configure(fg_color=mood_data["color"])
        self.current_mood_label.configure(text=f"{mood_data['icon']} {mood}")
        if song.get('is_favorite'):
            self.favorite_btn.configure(text="❤️ Убрать из избранного")
        else:
            self.favorite_btn.configure(text="🤍 Добавить в избранное")
    
    def change_volume(self, value):
        self.volume = value
        pygame.mixer.music.set_volume(value)
    
    # --------------------------------------------------------
    # Избранное, настроение
    # --------------------------------------------------------
    def toggle_favorite(self):
        if not self.filtered_playlist:
            return
        song = self.filtered_playlist[self.current_song_index]
        song['is_favorite'] = not song.get('is_favorite', False)
        if song['is_favorite']:
            if song not in self.favorites:
                self.favorites.append(song)
            self.favorite_btn.configure(text="❤️ Убрать из избранного")
        else:
            if song in self.favorites:
                self.favorites.remove(song)
            self.favorite_btn.configure(text="🤍 Добавить в избранное")
        self.display_playlist(self.filtered_playlist)
        self.save_data()
    
    def toggle_favorite_from_list(self, index):
        song = self.filtered_playlist[index]
        song['is_favorite'] = not song.get('is_favorite', False)
        if song['is_favorite']:
            if song not in self.favorites:
                self.favorites.append(song)
        else:
            if song in self.favorites:
                self.favorites.remove(song)
        self.display_playlist(self.filtered_playlist)
        self.save_data()
        if index == self.current_song_index:
            self.update_song_info_panel(song)
    
    def change_current_song_mood(self):
        if not self.filtered_playlist:
            return
        song = self.filtered_playlist[self.current_song_index]
        new_mood = MoodSelector.show_mood_dialog(self.root, song)
        if new_mood:
            song['mood'] = new_mood
            self.update_song_info_panel(song)
            self.display_playlist(self.filtered_playlist)
            self.update_mood_stats()
            self.save_data()
    
    def update_mood_stats(self):
        if not self.current_playlist:
            self.mood_stats_text.configure(text="Загрузите треки для статистики")
            return
        total = len(self.current_playlist)
        text = f"Всего треков: {total}\n\n"
        for mood_name in MoodSelector.MOODS:
            cnt = sum(1 for s in self.current_playlist if s.get('mood') == mood_name)
            perc = (cnt / total * 100) if total > 0 else 0
            text += f"{mood_name[:2]} {mood_name}: {cnt} ({perc:.1f}%)\n"
        self.mood_stats_text.configure(text=text)
    
    # --------------------------------------------------------
    # Плейлисты
    # --------------------------------------------------------
    def show_all_songs(self):
        self.playlist_manager.current_playlist_name = "Все треки"
        if self.shuffle_mode:
            self.toggle_shuffle()
        self.filter_by_mood("Все")
        self.update_playlists_display()
    
    def show_favorites(self):
        self.playlist_manager.current_playlist_name = "Любимые треки"
        if self.shuffle_mode:
            self.toggle_shuffle()
        self.filtered_playlist = self.favorites.copy()
        self.playlist_title.configure(text="❤️ Любимые треки")
        self.filter_indicator.configure(text="")
        self.display_playlist(self.filtered_playlist)
        self.song_count_label.configure(text=f"{len(self.filtered_playlist)} треков")
        self.update_playlists_display()
        self.remove_from_playlist_btn.pack_forget()
    
    def filter_by_mood(self, mood):
        self.current_mood_filter = mood
        if mood == "Все":
            self.all_moods_btn.configure(fg_color="#1DB954")
            for m, btn in self.mood_buttons.items():
                btn.configure(fg_color=MoodSelector.MOODS[m]["color"])
        else:
            self.all_moods_btn.configure(fg_color="gray")
            for m, btn in self.mood_buttons.items():
                btn.configure(fg_color="#666666" if m==mood else MoodSelector.MOODS[m]["color"])
        self.apply_mood_filter()
    
    def apply_mood_filter(self):
        src = self.get_current_source_playlist()
        if self.current_mood_filter == "Все":
            self.filtered_playlist = src.copy()
            self.playlist_title.configure(text=self.playlist_manager.current_playlist_name)
            self.filter_indicator.configure(text="")
        else:
            self.filtered_playlist = [s for s in src if s.get('mood') == self.current_mood_filter]
            md = MoodSelector.MOODS.get(self.current_mood_filter, {})
            self.playlist_title.configure(text=f"{md.get('icon', '')} {self.current_mood_filter}")
            self.filter_indicator.configure(text=f"(фильтр: {self.current_mood_filter})")
        self.display_playlist(self.filtered_playlist)
        self.song_count_label.configure(text=f"{len(self.filtered_playlist)} треков")
        
        if not self.shuffle_mode:
            self.original_playlist = self.filtered_playlist.copy()
    
    def get_current_source_playlist(self):
        cur = self.playlist_manager.current_playlist_name
        if cur == "Все треки":
            return self.current_playlist
        elif cur == "Любимые треки":
            return self.favorites
        else:
            return self.playlist_manager.get_playlist_songs(cur)
    
    def display_playlist(self, playlist):
        for w in self.tracks_container.winfo_children():
            w.destroy()
        if not playlist:
            ctk.CTkLabel(self.tracks_container, text="Нет треков\nДобавьте из локальных файлов",
                         font=ctk.CTkFont(size=16)).pack(expand=True)
            return
        for i, song in enumerate(playlist):
            frame = ctk.CTkFrame(self.tracks_container, height=50, corner_radius=5)
            frame.pack(fill="x", pady=2)
            frame.pack_propagate(False)
            frame.bind("<Button-1>", lambda e, idx=i: self.play_song(idx))
            
            ctk.CTkLabel(frame, text=str(i+1), width=40).pack(side="left", padx=5)
            ctk.CTkLabel(frame, text=song.get('mood', "🎵")[:2], width=80).pack(side="left", padx=5)
            ctk.CTkLabel(frame, text=song['title'], width=200, anchor="w").pack(side="left", padx=5)
            ctk.CTkLabel(frame, text=song['artist'], width=150, anchor="w").pack(side="left", padx=5)
            ctk.CTkLabel(frame, text=song['album'], width=150, anchor="w").pack(side="left", padx=5)
            dur = str(timedelta(seconds=song['duration']))[2:7] if song['duration'] else "0:00"
            ctk.CTkLabel(frame, text=dur, width=80).pack(side="left", padx=5)
            fav_btn = ctk.CTkButton(frame, text="❤️" if song.get('is_favorite') else "🤍",
                                    width=50, command=lambda idx=i: self.toggle_favorite_from_list(idx))
            fav_btn.pack(side="left", padx=5)
    
    def load_local_files(self):
        files = filedialog.askopenfilenames(
            title="Выберите музыкальные файлы",
            filetypes=[("Audio Files", "*.mp3 *.wav *.ogg *.flac *.m4a")]
        )
        if not files:
            return
        new = []
        for f in files:
            try:
                info = self.get_song_info(f)
                if info and not any(s['path']==f for s in self.current_playlist):
                    new.append(info)
            except Exception as e:
                print(f"Ошибка {f}: {e}")
        if new:
            self.ask_mood_for_songs(new)
            self.current_playlist.extend(new)
            self.apply_mood_filter()
            self.update_mood_stats()
            self.save_data()
            messagebox.showinfo("Успех", f"Загружено {len(new)} треков!")
        else:
            messagebox.showinfo("Информация", "Новых треков не найдено")
    
    def ask_mood_for_songs(self, songs):
        if len(songs) == 1:
            mood = MoodSelector.show_mood_dialog(self.root, songs[0])
            songs[0]['mood'] = mood
        else:
            self.show_bulk_mood_dialog(songs)
    
    def show_bulk_mood_dialog(self, songs):
        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Выберите настроение")
        dialog.geometry("600x500")
        dialog.transient(self.root)
        dialog.grab_set()
        ctk.CTkLabel(dialog, text="Настроение для каждого трека", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=10)
        scroll = ctk.CTkScrollableFrame(dialog)
        scroll.pack(fill="both", expand=True, padx=20, pady=10)
        entries = []
        for s in songs:
            frame = ctk.CTkFrame(scroll)
            frame.pack(fill="x", pady=2)
            ctk.CTkLabel(frame, text=s['title'], width=200).pack(side="left", padx=5)
            mood_var = ctk.StringVar(value="🎵 Нейтральное")
            menu = ctk.CTkOptionMenu(frame, values=list(MoodSelector.MOODS.keys()), variable=mood_var, width=150)
            menu.pack(side="right", padx=5)
            entries.append({'song': s, 'mood_var': mood_var})
        def save():
            for e in entries:
                e['song']['mood'] = e['mood_var'].get()
            dialog.destroy()
        ctk.CTkButton(dialog, text="Сохранить", command=save, fg_color="#1DB954").pack(pady=10)
        dialog.wait_window()
    
    def get_song_info(self, path):
        try:
            audio = File(path)
            title = os.path.splitext(os.path.basename(path))[0]
            if audio and hasattr(audio, 'tags') and audio.tags:
                if 'TIT2' in audio.tags:
                    title = str(audio.tags['TIT2'])
            artist = "Неизвестный исполнитель"
            if audio and hasattr(audio, 'tags') and audio.tags and 'TPE1' in audio.tags:
                artist = str(audio.tags['TPE1'])
            album = "Неизвестный альбом"
            if audio and hasattr(audio, 'tags') and audio.tags and 'TALB' in audio.tags:
                album = str(audio.tags['TALB'])
            duration = int(audio.info.length) if audio and hasattr(audio, 'info') else 0
            return {'title': title, 'artist': artist, 'album': album, 'duration': duration,
                    'path': path, 'is_favorite': False, 'mood': "🎵 Нейтральное"}
        except:
            return None
    
    def create_playlist_dialog(self):
        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Новый плейлист")
        dialog.geometry("400x250")
        dialog.transient(self.root)
        dialog.grab_set()
        ctk.CTkLabel(dialog, text="Название плейлиста:").pack(pady=10)
        entry = ctk.CTkEntry(dialog, width=300)
        entry.pack(pady=5)
        def create():
            name = entry.get().strip()
            if name and self.playlist_manager.create_playlist(name):
                self.update_playlists_display()
                dialog.destroy()
            else:
                messagebox.showerror("Ошибка", "Некорректное имя или уже существует")
        ctk.CTkButton(dialog, text="Создать", command=create, fg_color="#1DB954").pack(pady=10)
    
    def show_add_to_playlist_dialog(self):
        if not self.filtered_playlist or self.current_song_index >= len(self.filtered_playlist):
            messagebox.showwarning("Предупреждение", "Сначала выберите трек")
            return
        song = self.filtered_playlist[self.current_song_index]
        user_pl = [n for n in self.playlist_manager.playlists if n not in ("Все треки","Любимые треки")]
        if not user_pl:
            messagebox.showinfo("Информация", "Нет плейлистов. Создайте новый.")
            self.create_playlist_dialog()
            return
        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Добавить в плейлист")
        dialog.geometry("400x400")
        dialog.transient(self.root)
        dialog.grab_set()
        ctk.CTkLabel(dialog, text=f"Трек: {song['title']}").pack(pady=5)
        scroll = ctk.CTkScrollableFrame(dialog)
        scroll.pack(fill="both", expand=True, padx=20, pady=10)
        for pl in user_pl:
            frame = ctk.CTkFrame(scroll)
            frame.pack(fill="x", pady=2)
            ctk.CTkLabel(frame, text=pl).pack(side="left", padx=5)
            def add(p=pl):
                self.playlist_manager.add_to_playlist(p, song)
                dialog.destroy()
                messagebox.showinfo("Успех", f"Добавлено в {p}")
            ctk.CTkButton(frame, text="+", width=30, command=add).pack(side="right", padx=5)
        ctk.CTkButton(dialog, text="Новый плейлист", command=lambda: [dialog.destroy(), self.create_playlist_dialog()]).pack(pady=10)
    
    def remove_from_current_playlist(self):
        cur = self.playlist_manager.current_playlist_name
        if cur in ("Все треки","Любимые треки"):
            messagebox.showinfo("Информация", "Нельзя удалять из системных плейлистов")
            return
        if not self.filtered_playlist or self.current_song_index >= len(self.filtered_playlist):
            return
        song = self.filtered_playlist[self.current_song_index]
        if messagebox.askyesno("Подтверждение", f"Удалить '{song['title']}' из {cur}?"):
            self.playlist_manager.remove_from_playlist(cur, song['path'])
            self.show_playlist(cur)
    
    def show_playlist(self, name):
        self.playlist_manager.current_playlist_name = name
        if self.shuffle_mode:
            self.toggle_shuffle()
        if name == "Все треки":
            self.filtered_playlist = self.current_playlist.copy()
            self.playlist_title.configure(text="Все треки")
        elif name == "Любимые треки":
            self.filtered_playlist = self.favorites.copy()
            self.playlist_title.configure(text="❤️ Любимые треки")
        else:
            self.filtered_playlist = self.playlist_manager.get_playlist_songs(name)
            self.playlist_title.configure(text=f"📋 {name}")
        self.filter_indicator.configure(text="")
        self.display_playlist(self.filtered_playlist)
        self.song_count_label.configure(text=f"{len(self.filtered_playlist)} треков")
        if name in ("Все треки","Любимые треки"):
            self.remove_from_playlist_btn.pack_forget()
        else:
            self.remove_from_playlist_btn.pack(side="left", padx=2)
    
    def update_playlists_display(self):
        for w in self.playlists_frame.winfo_children():
            w.destroy()
        for name, cmd in [("Все треки", self.show_all_songs), ("Любимые треки", self.show_favorites)]:
            btn = ctk.CTkButton(self.playlists_frame, text=name, command=cmd, height=35, anchor="w",
                                fg_color="transparent" if name!=self.playlist_manager.current_playlist_name else "#1DB954")
            btn.pack(fill="x", pady=1)
        ctk.CTkFrame(self.playlists_frame, height=1, fg_color="gray").pack(fill="x", pady=5)
        for name in sorted(self.playlist_manager.playlists.keys()):
            if name in ("Все треки","Любимые треки"):
                continue
            pl = self.playlist_manager.playlists[name]
            frame = ctk.CTkFrame(self.playlists_frame, fg_color="transparent")
            frame.pack(fill="x", pady=1)
            btn = ctk.CTkButton(frame, text=f"📋 {name} ({pl['song_count']})",
                                command=lambda n=name: self.show_playlist(n),
                                height=35, anchor="w",
                                fg_color="transparent" if name!=self.playlist_manager.current_playlist_name else "#1DB954")
            btn.pack(side="left", fill="x", expand=True)
            del_btn = ctk.CTkButton(frame, text="🗑", width=30, height=30,
                                    command=lambda n=name: self.delete_playlist_confirm(n))
            del_btn.pack(side="right", padx=2)
    
    def delete_playlist_confirm(self, name):
        if messagebox.askyesno("Удаление", f"Удалить плейлист '{name}'?"):
            self.playlist_manager.delete_playlist(name)
            self.update_playlists_display()
            self.show_all_songs()
    
    def search_songs(self, event=None):
        query = self.search_entry.get().lower()
        if not query:
            self.apply_mood_filter()
            return
        src = self.get_current_source_playlist()
        res = [s for s in src if query in s['title'].lower() or query in s['artist'].lower() or query in s['album'].lower()]
        self.filtered_playlist = res
        self.playlist_title.configure(text=f"Результаты поиска: '{query}'")
        self.display_playlist(res)
        self.song_count_label.configure(text=f"{len(res)} треков")
    
    # --------------------------------------------------------
    # Сохранение, загрузка
    # --------------------------------------------------------
    def load_data(self):
        try:
            if os.path.exists("music_player_data.json"):
                with open("music_player_data.json", "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for fav in data.get('favorites', []):
                        if os.path.exists(fav.get('path', '')):
                            self.favorites.append(fav)
                    for song in data.get('current_playlist', []):
                        if os.path.exists(song.get('path', '')):
                            song['is_favorite'] = any(f.get('path')==song.get('path') for f in self.favorites)
                            self.current_playlist.append(song)
        except Exception as e:
            print(f"Ошибка загрузки: {e}")
    
    def save_data(self):
        try:
            with open("music_player_data.json", "w", encoding="utf-8") as f:
                json.dump({'favorites': self.favorites, 'current_playlist': self.current_playlist},
                          f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Ошибка сохранения: {e}")
    
    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    app = MusicPlayer()
    app.run()