import tkinter as tk
from tkinter import ttk, messagebox
import csv
import os
import random
import requests
import pygame
import io
import threading
import time
import webbrowser
import tempfile
import uuid
from urllib.parse import urlparse

# Coba atur environment variable untuk pygame sebelum inisialisasi
os.environ['SDL_AUDIODRIVER'] = 'directsound'  # Coba gunakan directsound sebagai fallback

class MusicPlayerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Music Recommendation App with Player")
        self.root.geometry("800x600")
        self.root.configure(bg="#f0f0f0")
        
        # Variables for audio playback
        self.currently_playing = None
        self.is_playing = False
        self.current_temp_file = None  # Untuk melacak file temporary saat ini
        
        # Initialize pygame mixer dengan error handling
        self.audio_available = self.init_audio()
        
        # Load data
        self.load_data()
        
        # Get unique genres
        self.genres = list(self.get_unique_genres())
        
        # Create UI
        self.create_widgets()
        
        # Bind window close event
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def init_audio(self):
        """Initialize audio system dengan error handling"""
        try:
            # Coba inisialisasi dengan parameter yang berbeda
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=1024)
            print("Audio initialized successfully with directsound")
            return True
        except pygame.error as e:
            print(f"Audio initialization failed: {e}")
            # Coba metode alternatif
            try:
                # Coba tanpa parameter spesifik
                pygame.mixer.init()
                print("Audio initialized successfully without specific parameters")
                return True
            except pygame.error as e:
                print(f"Secondary audio initialization failed: {e}")
                # Coba winmm sebagai fallback
                try:
                    os.environ['SDL_AUDIODRIVER'] = 'winmm'
                    pygame.mixer.init()
                    print("Audio initialized successfully with winmm")
                    return True
                except pygame.error as e:
                    print(f"Final audio initialization failed: {e}")
                    messagebox.showwarning(
                        "Peringatan Audio", 
                        "Tidak dapat menginisialisasi sistem audio. Fitur pemutaran lagu akan dinonaktifkan.\n\n"
                        "Pastikan perangkat audio Anda berfungsi dengan baik dan driver audio telah terinstall."
                    )
                    return False
    
    def load_data(self):
        """Load music and listening data from CSV files"""
        self.music_data = []
        self.listening_data = []
        
        try:
            # Load music info
            if os.path.exists('music_info_with_clusters.csv'):
                with open('music_info_with_clusters.csv', 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        self.music_data.append(row)
            
            # Load listening data
            if os.path.exists('user_listening_clean.csv'):
                with open('user_listening_clean.csv', 'r', encoding='utf-8') as f:
                    # Try different delimiters
                    try:
                        reader = csv.DictReader(f, delimiter=';')
                    except:
                        f.seek(0)
                        reader = csv.DictReader(f)
                    
                    for row in reader:
                        self.listening_data.append(row)
                        
        except Exception as e:
            messagebox.showwarning("Warning", f"Error loading data: {str(e)}")
    
    def get_unique_genres(self):
        """Extract unique genres from music data"""
        genres = set()
        for item in self.music_data:
            if 'genre' in item:
                genres.add(item['genre'])
        return sorted(genres)
    
    def create_widgets(self):
        """Create the application UI"""
        # Header
        header_frame = tk.Frame(self.root, bg="#f0f0f0")
        header_frame.pack(pady=10)
        
        tk.Label(
            header_frame, 
            text="🎵 Music Recommendation App with Player", 
            font=("Arial", 16, "bold"),
            bg="#f0f0f0"
        ).pack()
        
        # Tampilkan peringatan jika audio tidak tersedia
        if not self.audio_available:
            warning_label = tk.Label(
                header_frame,
                text="⚠️ Fitur pemutaran audio dinonaktifkan",
                font=("Arial", 10),
                fg="red",
                bg="#f0f0f0"
            )
            warning_label.pack(pady=5)
        
        tk.Label(
            header_frame,
            text="Pilih 2 genre dan 1 occasion untuk mendapatkan rekomendasi lagu",
            font=("Arial", 10),
            bg="#f0f0f0"
        ).pack(pady=5)
        
        # Genre selection
        genre_frame = tk.LabelFrame(self.root, text="Pilih 2 Genre", padx=10, pady=10, bg="#f0f0f0")
        genre_frame.pack(pady=10, padx=20, fill="x")
        
        tk.Label(genre_frame, text="Genre 1:", bg="#f0f0f0").grid(row=0, column=0, sticky="w", pady=5)
        self.genre1_var = tk.StringVar()
        genre1_combo = ttk.Combobox(
            genre_frame, 
            textvariable=self.genre1_var,
            values=self.genres,
            state="readonly",
            width=30
        )
        genre1_combo.grid(row=0, column=1, padx=5, pady=5)
        
        tk.Label(genre_frame, text="Genre 2:", bg="#f0f0f0").grid(row=1, column=0, sticky="w", pady=5)
        self.genre2_var = tk.StringVar()
        genre2_combo = ttk.Combobox(
            genre_frame, 
            textvariable=self.genre2_var,
            values=self.genres,
            state="readonly",
            width=30
        )
        genre2_combo.grid(row=1, column=1, padx=5, pady=5)
        
        # Occasion selection
        occasion_frame = tk.LabelFrame(self.root, text="Pilih Occasion", padx=10, pady=10, bg="#f0f0f0")
        occasion_frame.pack(pady=10, padx=20, fill="x")
        
        self.occasion_var = tk.StringVar()
        occasions = [("Driving", "driving"), ("Studying", "studying"), ("Dining", "dining")]
        
        for i, (text, value) in enumerate(occasions):
            tk.Radiobutton(
                occasion_frame, 
                text=text, 
                variable=self.occasion_var,
                value=value,
                bg="#f0f0f0"
            ).grid(row=0, column=i, padx=10, pady=5, sticky="w")
        
        # Button
        button_frame = tk.Frame(self.root, bg="#f0f0f0")
        button_frame.pack(pady=10)
        
        self.recommend_button = tk.Button(
            button_frame, 
            text="Dapatkan Rekomendasi", 
            command=self.get_recommendations,
            bg="#4CAF50",
            fg="white",
            font=("Arial", 10, "bold"),
            padx=20,
            pady=5
        )
        self.recommend_button.pack()
        
        # Player controls (hanya ditampilkan jika audio tersedia)
        if self.audio_available:
            player_frame = tk.LabelFrame(self.root, text="Pemutar Musik", padx=10, pady=10, bg="#f0f0f0")
            player_frame.pack(pady=10, padx=20, fill="x")
            
            self.play_button = tk.Button(
                player_frame,
                text="▶ Putar Preview",
                command=self.play_preview,
                bg="#2196F3",
                fg="white",
                state="disabled"
            )
            self.play_button.pack(side=tk.LEFT, padx=5)
            
            self.open_browser_button = tk.Button(
                player_frame,
                text="🌐 Buka di Browser",
                command=self.open_in_browser,
                bg="#FF9800",
                fg="white",
                state="disabled"
            )
            self.open_browser_button.pack(side=tk.LEFT, padx=5)
            
            self.stop_button = tk.Button(
                player_frame,
                text="⏹ Berhenti",
                command=self.stop_preview,
                bg="#F44336",
                fg="white",
                state="disabled"
            )
            self.stop_button.pack(side=tk.LEFT, padx=5)
            
            self.volume_scale = tk.Scale(
                player_frame,
                from_=0,
                to=100,
                orient=tk.HORIZONTAL,
                label="Volume",
                length=200,
                command=self.set_volume
            )
            self.volume_scale.set(70)
            self.volume_scale.pack(side=tk.RIGHT, padx=5)
            
            # Currently playing label
            self.playing_label = tk.Label(
                player_frame,
                text="Tidak ada lagu yang diputar",
                bg="#f0f0f0",
                fg="#666666"
            )
            self.playing_label.pack(side=tk.LEFT, padx=20)
        
        # Results frame
        results_frame = tk.LabelFrame(self.root, text="Rekomendasi Lagu", padx=10, pady=10, bg="#f0f0f0")
        results_frame.pack(pady=10, padx=20, fill="both", expand=True)
        
        # Create a treeview for results
        columns = ("no", "title", "artist", "tempo", "energy", "popularity")
        self.results_tree = ttk.Treeview(
            results_frame,
            columns=columns,
            show="headings",
            height=10
        )
        
        # Define headings
        self.results_tree.heading("no", text="No")
        self.results_tree.heading("title", text="Judul Lagu")
        self.results_tree.heading("artist", text="Artis")
        self.results_tree.heading("tempo", text="Tempo")
        self.results_tree.heading("energy", text="Energy")
        self.results_tree.heading("popularity", text="Popularitas")
        
        # Define column widths
        self.results_tree.column("no", width=40, anchor="center")
        self.results_tree.column("title", width=200)
        self.results_tree.column("artist", width=150)
        self.results_tree.column("tempo", width=60, anchor="center")
        self.results_tree.column("energy", width=60, anchor="center")
        self.results_tree.column("popularity", width=80, anchor="center")
        
        # Add scrollbar
        scrollbar = ttk.Scrollbar(results_frame, orient=tk.VERTICAL, command=self.results_tree.yview)
        self.results_tree.configure(yscrollcommand=scrollbar.set)
        
        # Pack treeview and scrollbar
        self.results_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Bind selection event
        self.results_tree.bind("<<TreeviewSelect>>", self.on_song_select)
        
        # Status bar
        self.status_var = tk.StringVar()
        self.status_var.set("Silakan pilih genre dan occasion")
        status_bar = tk.Label(
            self.root, 
            textvariable=self.status_var,
            relief=tk.SUNKEN,
            anchor=tk.W,
            bg="#f0f0f0"
        )
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def get_songs_from_genres(self, genre1, genre2):
        """Get songs from the selected genres"""
        songs = []
        for item in self.music_data:
            if item.get('genre') in [genre1, genre2]:
                songs.append(item)
        return songs
    
    def get_song_popularity(self, track_id):
        """Calculate song popularity based on playcount"""
        playcount = 0
        for item in self.listening_data:
            if item.get('track_id') == track_id:
                try:
                    playcount += int(item.get('playcount', 0))
                except ValueError:
                    pass
        return playcount
    
    def recommend_songs(self, genre1, genre2, occasion, top_n=20):
        """Get song recommendations based on genres and occasion"""
        # Get songs from the selected genres
        songs = self.get_songs_from_genres(genre1, genre2)
        
        if not songs:
            return []
        
        # Calculate popularity for each song
        song_popularity = []
        for song in songs:
            track_id = song.get('track_id', '')
            popularity = self.get_song_popularity(track_id)
            
            # Get tempo and energy values
            try:
                tempo = float(song.get('tempo', 0))
                energy = float(song.get('energy', 0))
            except ValueError:
                tempo = 0
                energy = 0
            
            # Gunakan 'spotify_preview_url' sebagai ganti 'preview_url'
            preview_url = song.get('spotify_preview_url', '')
            
            song_popularity.append({
                'track_id': track_id,
                'name': song.get('name', 'Unknown'),
                'artist': song.get('artist', 'Unknown Artist'),
                'tempo': tempo,
                'energy': energy,
                'popularity': popularity,
                'preview_url': preview_url  # Menggunakan spotify_preview_url
            })
        
        # Filter based on occasion
        if occasion == 'driving':
            # Driving: tempo > 100
            filtered = [s for s in song_popularity if s['tempo'] > 100]
            # Fallback if not enough songs
            if len(filtered) < top_n:
                filtered = [s for s in song_popularity if s['tempo'] > 90]
            if len(filtered) < top_n:
                filtered = [s for s in song_popularity if s['tempo'] > 80]
        
        elif occasion == 'studying':
            # Studying: tempo < 80 and energy < 0.5
            filtered = [s for s in song_popularity if s['tempo'] < 80 and s['energy'] < 0.5]
            # Fallback if not enough songs
            if len(filtered) < top_n:
                filtered = [s for s in song_popularity if s['tempo'] < 90 and s['energy'] < 0.6]
            if len(filtered) < top_n:
                filtered = [s for s in song_popularity if s['tempo'] < 100 and s['energy'] < 0.7]
        
        elif occasion == 'dining':
            # Dining: tempo < 65
            filtered = [s for s in song_popularity if s['tempo'] < 65]
            # Fallback if not enough songs
            if len(filtered) < top_n:
                filtered = [s for s in song_popularity if s['tempo'] < 75]
            if len(filtered) < top_n:
                filtered = [s for s in song_popularity if s['tempo'] < 85]
        else:
            filtered = song_popularity
        
        # Sort by popularity and take top_n
        filtered.sort(key=lambda x: x['popularity'], reverse=True)
        return filtered[:top_n]
    
    def get_recommendations(self):
        """Handle the recommendation button click"""
        genre1 = self.genre1_var.get()
        genre2 = self.genre2_var.get()
        occasion = self.occasion_var.get()
        
        # Validate inputs
        if not genre1 or not genre2:
            messagebox.showerror("Error", "Silakan pilih kedua genre!")
            return
        
        if not occasion:
            messagebox.showerror("Error", "Silakan pilih occasion!")
            return
        
        if genre1 == genre2:
            messagebox.showerror("Error", "Silakan pilih dua genre yang berbeda!")
            return
        
        # Update status
        self.status_var.set("Memproses rekomendasi...")
        self.root.update()
        
        try:
            # Clear previous results
            for item in self.results_tree.get_children():
                self.results_tree.delete(item)
            
            # Get recommendations
            recommendations = self.recommend_songs(genre1, genre2, occasion)
            
            # Display results in treeview
            if not recommendations:
                messagebox.showinfo("Info", "Tidak ada rekomendasi yang ditemukan untuk kombinasi ini.")
            else:
                for i, song in enumerate(recommendations):
                    self.results_tree.insert("", "end", values=(
                        i+1,
                        song['name'],
                        song['artist'],
                        f"{song['tempo']:.1f}",
                        f"{song['energy']:.2f}",
                        song['popularity']
                    ), tags=(song['preview_url'],))
            
            # Update status
            self.status_var.set(f"Menampilkan {len(recommendations)} rekomendasi untuk {genre1} & {genre2} ({occasion})")
            
        except Exception as e:
            messagebox.showerror("Error", f"Terjadi kesalahan: {str(e)}")
            self.status_var.set("Error occurred")
    
    def on_song_select(self, event):
        """Handle song selection event"""
        if not self.audio_available:
            return
            
        selection = self.results_tree.selection()
        if selection:
            # Enable play button if preview URL exists
            preview_url = self.results_tree.item(selection[0], "tags")[0]
            
            # Debug: Print the URL to check if it's correct
            print(f"Preview URL: {preview_url}")
            
            if preview_url and preview_url.strip() != '':
                self.play_button.config(state="normal")
                self.open_browser_button.config(state="normal")
                self.currently_playing = preview_url
                
                # Get song info for display
                values = self.results_tree.item(selection[0], "values")
                song_name = values[1]
                artist = values[2]
                self.playing_label.config(text=f"Dipilih: {song_name} - {artist}")
            else:
                self.play_button.config(state="disabled")
                self.open_browser_button.config(state="disabled")
                self.playing_label.config(text="Lagu ini tidak memiliki cuplikan")
                self.currently_playing = None
    
    def play_preview(self):
        """Play the selected song preview"""
        if not self.audio_available or not self.currently_playing:
            return
        
        # Stop any currently playing audio
        self.stop_preview()
        
        # Update UI
        self.play_button.config(state="disabled", text="⏸ Jeda")
        self.stop_button.config(state="normal")
        self.status_var.set("Mengunduh cuplikan lagu...")
        
        # Start download and playback in a separate thread
        threading.Thread(target=self.download_and_play, daemon=True).start()
    
    def download_and_play(self):
        """Download and play the audio preview"""
        try:
            # Bersihkan file temporary sebelumnya jika ada
            self.cleanup_temp_file()
            
            # Set headers to mimic a browser request
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            # Download the audio file
            response = requests.get(self.currently_playing, headers=headers, stream=True)
            
            if response.status_code == 200:
                # Update UI on main thread
                self.root.after(0, lambda: self.status_var.set("Memuat cuplikan lagu..."))
                
                # Buat file temporary dengan nama unik
                temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.mp3')
                temp_filename = temp_file.name
                temp_file.close()
                
                # Simpan file temporary
                with open(temp_filename, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=1024):
                        if chunk:
                            f.write(chunk)
                
                # Simpan nama file temporary untuk pembersihan nanti
                self.current_temp_file = temp_filename
                
                # Load and play the audio
                pygame.mixer.music.load(temp_filename)
                pygame.mixer.music.play()
                
                # Update UI on main thread
                self.root.after(0, lambda: self.play_button.config(
                    state="normal", 
                    text="⏸ Jeda",
                    command=self.pause_preview
                ))
                
                # Wait for playback to finish
                while pygame.mixer.music.get_busy():
                    time.sleep(0.1)
                
                # Clean up when playback finishes
                self.cleanup_temp_file()
                
                self.root.after(0, self.reset_playback_ui)
            else:
                self.root.after(0, lambda: messagebox.showerror("Error", 
                    f"Gagal mengunduh cuplikan lagu. Kode status: {response.status_code}\n\n"
                    f"Coba buka link di browser untuk memastikan link berfungsi."))
                self.root.after(0, self.reset_playback_ui)
                
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", f"Terjadi kesalahan: {str(e)}"))
            self.root.after(0, self.reset_playback_ui)
    
    def cleanup_temp_file(self):
        """Bersihkan file temporary jika ada"""
        if self.current_temp_file and os.path.exists(self.current_temp_file):
            try:
                # Hentikan pemutaran musik terlebih dahulu
                pygame.mixer.music.stop()
                
                # Tunggu sebentar untuk memastikan file tidak terkunci
                time.sleep(0.1)
                
                # Hapus file
                os.remove(self.current_temp_file)
                print(f"Deleted temp file: {self.current_temp_file}")
            except Exception as e:
                print(f"Error deleting temp file: {e}")
            finally:
                self.current_temp_file = None
    
    def open_in_browser(self):
        """Open the preview URL in the default web browser"""
        if self.currently_playing:
            print(f"Opening URL: {self.currently_playing}")
            webbrowser.open(self.currently_playing)
    
    def pause_preview(self):
        """Pause the currently playing preview"""
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.pause()
            self.play_button.config(text="▶ Lanjutkan", command=self.unpause_preview)
    
    def unpause_preview(self):
        """Unpause the currently playing preview"""
        pygame.mixer.music.unpause()
        self.play_button.config(text="⏸ Jeda", command=self.pause_preview)
    
    def stop_preview(self):
        """Stop the currently playing preview"""
        pygame.mixer.music.stop()
        self.cleanup_temp_file()
        self.reset_playback_ui()
    
    def reset_playback_ui(self):
        """Reset the playback UI to its initial state"""
        self.play_button.config(
            state="normal" if self.currently_playing else "disabled",
            text="▶ Putar Preview",
            command=self.play_preview
        )
        self.stop_button.config(state="disabled")
        self.status_var.set("Pemutaran dihentikan")
    
    def set_volume(self, volume):
        """Set the playback volume"""
        pygame.mixer.music.set_volume(float(volume) / 100)
    
    def on_closing(self):
        """Handle application closing"""
        if self.audio_available:
            self.cleanup_temp_file()
            pygame.mixer.music.stop()
            pygame.mixer.quit()
        self.root.destroy()

# Run the application
if __name__ == "__main__":
    root = tk.Tk()
    app = MusicPlayerApp(root)
    root.mainloop()