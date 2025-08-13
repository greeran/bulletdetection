import cv2
import numpy as np
import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
from datetime import datetime

class BulletHoleDetector:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Bullet Hole Detection System")
        self.root.geometry("800x600")
        
        # Camera and detection variables
        self.cap = None
        self.is_running = False
        self.detection_thread = None
        self.roi = None  # Region of Interest (rectangle)
        self.reference_frame = None
        self.bullet_holes = []
        
        # Detection parameters
        self.min_hole_area = 20
        self.max_hole_area = 500
        self.detection_sensitivity = 30
        

        
        self.setup_ui()
        
    def setup_ui(self):
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Camera selection
        ttk.Label(main_frame, text="Camera:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.camera_var = tk.StringVar(value="0")
        camera_combo = ttk.Combobox(main_frame, textvariable=self.camera_var, 
                                   values=["0", "1", "2"], width=10)
        camera_combo.grid(row=0, column=1, sticky=tk.W, padx=5)
        
        # ROI coordinates
        roi_frame = ttk.LabelFrame(main_frame, text="Detection Rectangle (x, y, width, height)", padding="5")
        roi_frame.grid(row=1, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=10)
        
        ttk.Label(roi_frame, text="X:").grid(row=0, column=0, padx=5)
        self.roi_x = tk.IntVar(value=100)
        ttk.Entry(roi_frame, textvariable=self.roi_x, width=10).grid(row=0, column=1, padx=5)
        
        ttk.Label(roi_frame, text="Y:").grid(row=0, column=2, padx=5)
        self.roi_y = tk.IntVar(value=100)
        ttk.Entry(roi_frame, textvariable=self.roi_y, width=10).grid(row=0, column=3, padx=5)
        
        ttk.Label(roi_frame, text="Width:").grid(row=1, column=0, padx=5)
        self.roi_width = tk.IntVar(value=300)
        ttk.Entry(roi_frame, textvariable=self.roi_width, width=10).grid(row=1, column=1, padx=5)
        
        ttk.Label(roi_frame, text="Height:").grid(row=1, column=2, padx=5)
        self.roi_height = tk.IntVar(value=200)
        ttk.Entry(roi_frame, textvariable=self.roi_height, width=10).grid(row=1, column=3, padx=5)
        
        # Control buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=2, column=0, columnspan=4, pady=20)
        
        self.preview_btn = ttk.Button(button_frame, text="Preview Camera", command=self.preview_camera)
        self.preview_btn.grid(row=0, column=0, padx=5)
        
        self.stop_preview_btn = ttk.Button(button_frame, text="Stop Preview", command=self.stop_preview, state='disabled')
        self.stop_preview_btn.grid(row=0, column=1, padx=5)
        
        self.start_btn = ttk.Button(button_frame, text="Start Detection", command=self.start_detection)
        self.start_btn.grid(row=0, column=2, padx=5)
        
        self.stop_btn = ttk.Button(button_frame, text="Stop Detection", command=self.stop_detection, state='disabled')
        self.stop_btn.grid(row=0, column=3, padx=5)
        
        self.clear_btn = ttk.Button(button_frame, text="Clear Holes", command=self.clear_holes)
        self.clear_btn.grid(row=0, column=4, padx=5)
        
        # Detection settings
        settings_frame = ttk.LabelFrame(main_frame, text="Detection Settings", padding="5")
        settings_frame.grid(row=3, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=10)
        
        ttk.Label(settings_frame, text="Sensitivity:").grid(row=0, column=0, padx=5)
        self.sensitivity_var = tk.IntVar(value=30)
        sensitivity_scale = ttk.Scale(settings_frame, from_=10, to=100, variable=self.sensitivity_var, orient='horizontal')
        sensitivity_scale.grid(row=0, column=1, padx=5, sticky=(tk.W, tk.E))
        
        ttk.Label(settings_frame, text="Min Hole Size:").grid(row=1, column=0, padx=5)
        self.min_area_var = tk.IntVar(value=20)
        ttk.Entry(settings_frame, textvariable=self.min_area_var, width=10).grid(row=1, column=1, sticky=tk.W, padx=5)
        
        # Status and results
        self.status_label = ttk.Label(main_frame, text="Status: Ready")
        self.status_label.grid(row=4, column=0, columnspan=4, pady=10)
        
        # Bullet holes list
        list_frame = ttk.LabelFrame(main_frame, text="Detected Bullet Holes", padding="5")
        list_frame.grid(row=5, column=0, columnspan=4, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        
        self.holes_listbox = tk.Listbox(list_frame, height=8)
        self.holes_listbox.pack(fill='both', expand=True)
        
        scrollbar = ttk.Scrollbar(list_frame, orient='vertical', command=self.holes_listbox.yview)
        scrollbar.pack(side='right', fill='y')
        self.holes_listbox.configure(yscrollcommand=scrollbar.set)
        
        # Configure grid weights
        main_frame.columnconfigure(1, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.rowconfigure(5, weight=1)
        
    def preview_camera(self):
        """Preview camera feed with ROI overlay"""
        print("Preview camera button clicked")
        if self.cap is None:
            try:
                camera_id = int(self.camera_var.get())
                print(f"Opening camera {camera_id}")
                self.cap = cv2.VideoCapture(camera_id)
                if not self.cap.isOpened():
                    print(f"Failed to open camera {camera_id}")
                    messagebox.showerror("Error", f"Cannot open camera {camera_id}")
                    return
                print(f"Camera {camera_id} opened successfully")
            except ValueError:
                print("Invalid camera ID")
                messagebox.showerror("Error", "Invalid camera ID")
                return
        
        print("Starting preview thread")
        self.preview_active = True
        self.preview_thread = threading.Thread(target=self._preview_loop)
        self.preview_thread.daemon = True
        self.preview_thread.start()
        
        # Update button states
        self.preview_btn.config(state='disabled')
        self.stop_preview_btn.config(state='normal')
        print("Preview thread started")
        
    def _preview_loop(self):
        """Camera preview loop"""
        print("Preview loop started")
        
        # Small delay to ensure window is fully rendered
        time.sleep(0.1)
        
        while hasattr(self, 'preview_active') and self.preview_active:
            ret, frame = self.cap.read()
            if ret:
                # Draw ROI rectangle
                x, y, w, h = self.roi_x.get(), self.roi_y.get(), self.roi_width.get(), self.roi_height.get()
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                cv2.putText(frame, "Detection Area", (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                
                # Show existing bullet holes
                for hole in self.bullet_holes:
                    cv2.circle(frame, hole['position'], 5, (0, 0, 255), -1)
                    cv2.putText(frame, f"#{hole['id']}", (hole['position'][0] + 10, hole['position'][1]), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
                
                # Add instructions text to the frame
                cv2.putText(frame, "Press 'q' to quit preview", (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                cv2.putText(frame, "Close this window to exit", (10, 60), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                
                cv2.imshow("Camera Preview", frame)
                
                # Check for key press - only way to exit preview
                key = cv2.waitKey(30) & 0xFF  # Wait 30ms instead of 1ms
                if key != -1:  # Only print if a key was actually pressed
                    print(f"Key pressed: {key} (ASCII: {chr(key) if key < 128 else 'non-printable'})")
                if key == ord('q'):
                    print("Q key pressed, exiting preview")
                    break
            else:
                print("Failed to read frame from camera")
                break
        
        # Clean up
        print("Cleaning up preview")
        cv2.destroyAllWindows()
        self.preview_active = False
        
        # Update button states in main thread
        self.root.after(0, self._reset_preview_buttons)
        
    def start_detection(self):
        """Start bullet hole detection"""
        if self.cap is None:
            try:
                camera_id = int(self.camera_var.get())
                self.cap = cv2.VideoCapture(camera_id)
                if not self.cap.isOpened():
                    messagebox.showerror("Error", f"Cannot open camera {camera_id}")
                    return
            except ValueError:
                messagebox.showerror("Error", "Invalid camera ID")
                return
        
        # Stop preview if running
        if hasattr(self, 'preview_active'):
            self.preview_active = False
        
        # Update parameters
        self.detection_sensitivity = self.sensitivity_var.get()
        self.min_hole_area = self.min_area_var.get()
        
        # Capture reference frame
        ret, frame = self.cap.read()
        if ret:
            self.roi = (self.roi_x.get(), self.roi_y.get(), self.roi_width.get(), self.roi_height.get())
            x, y, w, h = self.roi
            self.reference_frame = cv2.cvtColor(frame[y:y+h, x:x+w], cv2.COLOR_BGR2GRAY)
            self.bullet_holes.clear()
            
            self.is_running = True
            self.detection_thread = threading.Thread(target=self._detection_loop)
            self.detection_thread.daemon = True
            self.detection_thread.start()
            
            self.start_btn.config(state='disabled')
            self.stop_btn.config(state='normal')
            self.status_label.config(text="Status: Detection Active")
            
            messagebox.showinfo("Detection Started", "Bullet hole detection is now active!")
        else:
            messagebox.showerror("Error", "Failed to capture reference frame")
    
    def _detection_loop(self):
        """Main detection loop"""
        hole_id = 1
        
        while self.is_running:
            ret, frame = self.cap.read()
            if not ret:
                break
            
            x, y, w, h = self.roi
            roi_frame = frame[y:y+h, x:x+w]
            gray_roi = cv2.cvtColor(roi_frame, cv2.COLOR_BGR2GRAY)
            
            # Compare with reference frame
            diff = cv2.absdiff(self.reference_frame, gray_roi)
            _, thresh = cv2.threshold(diff, self.detection_sensitivity, 255, cv2.THRESH_BINARY)
            
            # Morphological operations to clean up the image
            kernel = np.ones((3, 3), np.uint8)
            thresh = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
            thresh = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)
            
            # Find contours (potential bullet holes)
            contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            new_holes = []
            for contour in contours:
                area = cv2.contourArea(contour)
                if self.min_hole_area <= area <= self.max_hole_area:
                    # Check circularity (bullet holes should be roughly circular)
                    perimeter = cv2.arcLength(contour, True)
                    if perimeter > 0:
                        circularity = 4 * np.pi * area / (perimeter * perimeter)
                        if circularity > 0.3:  # Reasonable circularity threshold
                            # Get center of the hole
                            M = cv2.moments(contour)
                            if M["m00"] != 0:
                                cx = int(M["m10"] / M["m00"]) + x
                                cy = int(M["m01"] / M["m00"]) + y
                                
                                # Check if this is a new hole (not too close to existing ones)
                                is_new = True
                                for existing_hole in self.bullet_holes:
                                    distance = np.sqrt((cx - existing_hole['position'][0])**2 + 
                                                     (cy - existing_hole['position'][1])**2)
                                    if distance < 20:  # Minimum distance between holes
                                        is_new = False
                                        break
                                
                                if is_new:
                                    hole_info = {
                                        'id': hole_id,
                                        'position': (cx, cy),
                                        'area': area,
                                        'timestamp': datetime.now().strftime("%H:%M:%S")
                                    }
                                    self.bullet_holes.append(hole_info)
                                    new_holes.append(hole_info)
                                    hole_id += 1
            
            # Update UI with new holes
            if new_holes:
                self.root.after(0, self._update_ui_with_new_holes, new_holes)
            
            # Display detection frame
            display_frame = frame.copy()
            cv2.rectangle(display_frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            
            for hole in self.bullet_holes:
                cv2.circle(display_frame, hole['position'], 5, (0, 0, 255), -1)
                cv2.putText(display_frame, f"#{hole['id']}", 
                           (hole['position'][0] + 10, hole['position'][1]), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
            
            # Add status text
            cv2.putText(display_frame, "Detection Active - Press 'q' to stop", (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            cv2.imshow("Bullet Hole Detection", display_frame)
            
            # Check for key press to stop detection
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                print("Q key pressed in detection window, stopping detection")
                self.is_running = False
                break
            
            # Check if detection should stop
            if not self.is_running:
                break
            
            time.sleep(0.1)  # Small delay to prevent excessive CPU usage
        
        cv2.destroyAllWindows()
    

    
    def _update_ui_with_new_holes(self, new_holes):
        """Update UI with newly detected holes"""
        for hole in new_holes:
            hole_text = f"Hole #{hole['id']} at ({hole['position'][0]}, {hole['position'][1]}) - {hole['timestamp']}"
            self.holes_listbox.insert(tk.END, hole_text)
            self.holes_listbox.see(tk.END)
            
            # Show notification
            messagebox.showinfo("New Bullet Hole Detected!", 
                               f"Hole #{hole['id']} detected at position ({hole['position'][0]}, {hole['position'][1]})")
    
    def stop_preview(self):
        """Stop camera preview"""
        if hasattr(self, 'preview_active'):
            self.preview_active = False
        if hasattr(self, 'preview_thread') and self.preview_thread.is_alive():
            self.preview_thread.join()
        
        cv2.destroyAllWindows()
        self._reset_preview_buttons()
        print("Preview stopped")
    
    def _reset_preview_buttons(self):
        """Reset preview button states"""
        self.preview_btn.config(state='normal')
        self.stop_preview_btn.config(state='disabled')
    
    def stop_detection(self):
        """Stop bullet hole detection"""
        self.is_running = False
        if self.detection_thread and self.detection_thread.is_alive():
            self.detection_thread.join()
        
        self.start_btn.config(state='normal')
        self.stop_btn.config(state='disabled')
        self.status_label.config(text="Status: Detection Stopped")
        
        cv2.destroyAllWindows()
    
    def clear_holes(self):
        """Clear detected bullet holes"""
        self.bullet_holes.clear()
        self.holes_listbox.delete(0, tk.END)
        messagebox.showinfo("Cleared", "All detected bullet holes have been cleared.")
    
    def run(self):
        """Start the application"""
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()
    
    def on_closing(self):
        """Handle application closing"""
        self.is_running = False
        if hasattr(self, 'preview_active'):
            self.preview_active = False
        
        if self.cap:
            self.cap.release()
        cv2.destroyAllWindows()
        self.root.destroy()

if __name__ == "__main__":
    app = BulletHoleDetector()
    app.run()
