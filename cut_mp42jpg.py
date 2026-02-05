import cv2
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
import os

class VideoFrameSelector:
    def __init__(self, root):
        self.root = root
        self.root.title("Sélecteur de plage vidéo")
        self.root.geometry("900x800")

        # Taille maximale d'affichage
        self.max_width = 800
        self.max_height = 600

        # Variables vidéo
        self.cap = None
        self.video_path = None
        self.current_frame = 0
        self.start_frame = None
        self.end_frame = None
        self.fps = 25
        self.frame_count = 0
        self.playing = False  # lecture en cours

        # Zone d'affichage vidéo
        self.label = tk.Label(root, bg="black")
        self.label.pack(padx=10, pady=10)

        # Barre de défilement
        self.slider = tk.Scale(root, from_=0, to=100, orient=tk.HORIZONTAL, length=600, command=self.slider_move)
        self.slider.pack()

        # Zone de boutons
        controls = tk.Frame(root)
        controls.pack(pady=10)

        tk.Button(controls, text="Ouvrir vidéo", command=self.open_video).grid(row=0, column=0, padx=3)
        tk.Button(controls, text="<< Précédente", command=self.prev_frame).grid(row=0, column=1, padx=3)
        tk.Button(controls, text="▶ Lire / Pause", command=self.toggle_play).grid(row=0, column=2, padx=3)
        tk.Button(controls, text="Suivante >>", command=self.next_frame).grid(row=0, column=3, padx=3)
        tk.Button(controls, text="Marquer début", command=self.mark_start).grid(row=0, column=4, padx=3)
        tk.Button(controls, text="Marquer fin", command=self.mark_end).grid(row=0, column=5, padx=3)
        tk.Button(controls, text="Extraire images", command=self.extract_frames).grid(row=0, column=6, padx=3)
        tk.Button(controls, text="📸 Sauver image", command=self.save_current_frame).grid(row=0, column=7, padx=3)

        self.info_label = tk.Label(root, text="Aucune vidéo chargée", font=("Arial", 10))
        self.info_label.pack(pady=5)

    # ==================== OUVERTURE & AFFICHAGE ====================

    def open_video(self):
        video_path = filedialog.askopenfilename(filetypes=[("Vidéos", "*.mp4 *.avi *.mov")])
        if not video_path:
            return

        self.cap = cv2.VideoCapture(video_path)
        if not self.cap.isOpened():
            messagebox.showerror("Erreur", "Impossible de lire la vidéo.")
            return

        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 25
        self.frame_count = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.video_path = video_path
        self.video_name = os.path.splitext(os.path.basename(video_path))[0]
        self.current_frame = 0
        self.start_frame = None
        self.end_frame = None
        self.playing = False

        # Configurer le slider selon le nombre de frames
        self.slider.config(to=self.frame_count - 1)
        self.slider.set(0)

        self.show_frame()

    def show_frame(self):
        """Affiche la frame courante."""
        if self.cap is None:
            return

        self.cap.set(cv2.CAP_PROP_POS_FRAMES, self.current_frame)
        ret, frame = self.cap.read()
        if not ret:
            self.playing = False
            return

        # Conversion BGR -> RGB
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(frame_rgb)

        # Redimensionner si trop grand
        img = self.resize_to_fit(img)

        imgtk = ImageTk.PhotoImage(image=img)
        self.label.imgtk = imgtk
        self.label.config(image=imgtk)

        # Mise à jour du slider
        self.slider.set(self.current_frame)

        # Infos
        time_sec = self.current_frame / self.fps if self.fps else 0
        info = f"Frame {self.current_frame}/{self.frame_count} | Temps: {time_sec:.2f}s"
        if self.start_frame is not None:
            info += f" | Début: {self.start_frame}"
        if self.end_frame is not None:
            info += f" | Fin: {self.end_frame}"
        self.info_label.config(text=info)

    def resize_to_fit(self, img):
        """Redimensionne l'image si elle dépasse la taille maximale."""
        width, height = img.size
        if width > self.max_width or height > self.max_height:
            ratio = min(self.max_width / width, self.max_height / height)
            new_size = (int(width * ratio), int(height * ratio))
            img = img.resize(new_size, Image.LANCZOS)
        return img

    # ==================== NAVIGATION ====================

    def next_frame(self):
        if self.cap and self.current_frame < self.frame_count - 1:
            self.current_frame += 1
            self.show_frame()

    def prev_frame(self):
        if self.cap and self.current_frame > 0:
            self.current_frame -= 1
            self.show_frame()

    def slider_move(self, val):
        """Déplacement via la barre."""
        if self.cap:
            self.current_frame = int(float(val))
            self.show_frame()

    # ==================== LECTURE ====================

    def toggle_play(self):
        if not self.cap:
            return
        self.playing = not self.playing
        if self.playing:
            self.play_video()

    def play_video(self):
        if not self.playing or not self.cap:
            return

        self.current_frame += 1
        if self.current_frame >= self.frame_count:
            self.playing = False
            return

        self.show_frame()
        delay = int(1000 / self.fps)
        self.root.after(delay, self.play_video)

    # ==================== MARQUAGE ET EXTRACTION ====================

    def mark_start(self):
        self.start_frame = self.current_frame
        self.show_frame()

    def mark_end(self):
        self.end_frame = self.current_frame
        self.show_frame()

    def extract_frames(self):
        if not self.cap or self.start_frame is None or self.end_frame is None:
            messagebox.showwarning("Erreur", "Veuillez marquer un début et une fin.")
            return

        save_dir = filedialog.askdirectory(title="Choisir dossier de sortie")
        if not save_dir:
            return

        self.cap.set(cv2.CAP_PROP_POS_FRAMES, self.start_frame)
        frame_num = self.start_frame
        while frame_num <= self.end_frame:
            ret, frame = self.cap.read()
            if not ret:
                break
            filename = os.path.join(save_dir, f"{self.video_name}_frame_{frame_num:05d}.jpg")
            cv2.imwrite(filename, frame)
            frame_num += 1

        messagebox.showinfo("Terminé", f"Images extraites dans :\n{save_dir}")

    # ==================== SAUVEGARDE IMAGE UNIQUE ====================

    def save_current_frame(self):
        """Sauvegarde uniquement l'image actuelle."""
        if not self.cap:
            messagebox.showwarning("Erreur", "Aucune vidéo chargée.")
            return

        save_dir = filedialog.askdirectory(title="Choisir dossier de sortie")
        if not save_dir:
            return

        # Lire la frame actuelle
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, self.current_frame)
        ret, frame = self.cap.read()
        if not ret:
            messagebox.showerror("Erreur", "Impossible de lire la frame actuelle.")
            return

        filename = os.path.join(save_dir, f"{self.video_name}_frame_{self.current_frame:05d}.jpg")
        cv2.imwrite(filename, frame)
        messagebox.showinfo("Image enregistrée", f"Image sauvegardée :\n{filename}")


# ==================== LANCEMENT ====================

if __name__ == "__main__":
    root = tk.Tk()
    app = VideoFrameSelector(root)
    root.mainloop()
