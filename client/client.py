import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
from socketio import Client
import requests
import os
from datetime import datetime


class FileShareClient:

    def __init__(self):
        # Main window
        self.root = tk.Tk()
        self.root.title("LAN File Sharing - Client")
        self.root.geometry("600x500")
        self.root.configure(bg='#f0f0f0')

        # Socket client
        self.sio = Client()
        self.server_url = "http://localhost:5000"
        self.connected = False
        
        # Store file data for downloads
        self.file_data = []

        # Download folder
        self.download_folder = os.path.join(os.path.dirname(__file__), "downloads")
        os.makedirs(self.download_folder, exist_ok=True)

        # Setup UI
        self.setup_ui()

        # Connect to server
        self.connect_to_server()

    # ========================================
    # UI SETUP
    # ========================================

    def setup_ui(self):
        """Create all UI elements"""
        
        # Title bar
        title_frame = tk.Frame(self.root, bg='#2c3e50', height=60)
        title_frame.pack(fill='x')
        title_frame.pack_propagate(False)

        title_label = tk.Label(
            title_frame,
            text="📁 LAN File Sharing",
            font=('Arial', 18, 'bold'),
            bg='#2c3e50',
            fg='white'
        )
        title_label.pack(pady=15)

        # Connection status
        self.status_frame = tk.Frame(self.root, bg='#ecf0f1', height=40)
        self.status_frame.pack(fill='x')
        self.status_frame.pack_propagate(False)

        self.status_label = tk.Label(
            self.status_frame,
            text="⚫ Disconnected",
            font=('Arial', 10),
            bg='#ecf0f1',
            fg='#e74c3c'
        )
        self.status_label.pack(pady=10)

        # File list section
        list_frame = tk.Frame(self.root, bg='#f0f0f0')
        list_frame.pack(fill='both', expand=True, padx=20, pady=10)

        list_label = tk.Label(
            list_frame,
            text="Available Files:",
            font=('Arial', 12, 'bold'),
            bg='#f0f0f0'
        )
        list_label.pack(anchor='w', pady=(0, 5))

        # Scrollable file list
        self.file_listbox = tk.Listbox(
            list_frame,
            font=('Courier', 10),
            selectmode=tk.SINGLE,
            height=15,
            bg='white',
            relief=tk.SUNKEN,
            borderwidth=2
        )
        self.file_listbox.pack(fill='both', expand=True)

        # Scrollbar
        scrollbar = tk.Scrollbar(self.file_listbox)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.file_listbox.config(yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.file_listbox.yview)

        # Buttons
        button_frame = tk.Frame(self.root, bg='#f0f0f0')
        button_frame.pack(fill='x', padx=20, pady=10)

        self.download_btn = tk.Button(
            button_frame,
            text="📥 Download",
            font=('Arial', 11, 'bold'),
            bg='#3498db',
            fg='white',
            command=self.download_selected,
            relief=tk.RAISED,
            borderwidth=3,
            padx=20,
            pady=10
        )
        self.download_btn.pack(side='left', padx=5)

        self.upload_btn = tk.Button(
            button_frame,
            text="📤 Upload",
            font=('Arial', 11, 'bold'),
            bg='#e67e22',
            fg='white',
            command=self.upload_file,
            relief=tk.RAISED,
            borderwidth=3,
            padx=20,
            pady=10
        )
        self.upload_btn.pack(side='left', padx=5)

        self.refresh_btn = tk.Button(
            button_frame,
            text="🔄 Refresh",
            font=('Arial', 11, 'bold'),
            bg='#2ecc71',
            fg='white',
            command=self.refresh_file_list,
            relief=tk.RAISED,
            borderwidth=3,
            padx=20,
            pady=10
        )
        self.refresh_btn.pack(side='left', padx=5)

    # ========================================
    # SERVER CONNECTION
    # ========================================

    def connect_to_server(self):
        """Connect to server via WebSocket"""
        try:
            print(f"Connecting to {self.server_url}...")
            
            # Setup event handlers BEFORE connecting
            self.sio.on('connect', self.on_connect)
            self.sio.on('disconnect', self.on_disconnect)
            self.sio.on('connection_response', self.on_connection_response)
            self.sio.on('file_history', self.on_file_history)
            self.sio.on('new_file', self.on_new_file)
            
            # Connect to server
            self.sio.connect(self.server_url)
            
        except Exception as e:
            print(f"Connection error: {str(e)}")
            messagebox.showerror("Connection Error", f"Could not connect to server:\n{str(e)}")
            self.update_status(False)

    # ========================================
    # WebSocket Event Handlers
    # ========================================

    def on_connect(self):
        """Called when connected to server"""
        print("Connected to server!")
        self.connected = True
        self.update_status(True)

    def on_disconnect(self):
        """Called when disconnected from server"""
        print("Disconnected from server")
        self.connected = False
        self.update_status(False)

    def on_connection_response(self, data):
        """Server sends connection confirmation"""
        print(f"Server response: {data.get('message')}")

    def on_file_history(self, data):
        """Receive existing files from server"""
        files = data.get('files', [])
        print(f"Received {len(files)} files from server")
        self.display_files(files)

    def on_new_file(self, file_info):
        """Real-time notification when new file uploaded"""
        print(f"New file uploaded: {file_info.get('filename')}")
        self.add_file_to_list(file_info)
        
        # Show notification
        messagebox.showinfo(
            "New File Available", 
            f"{file_info.get('filename')}\n"
            f"Size: {self.format_file_size(file_info.get('size', 0))}"
        )

    # ========================================
    # UI Update Methods
    # ========================================

    def update_status(self, connected):
        """Update connection status display"""
        if connected:
            self.status_label.config(
                text="🟢 Connected",
                fg='#27ae60'
            )
        else:
            self.status_label.config(
                text="⚫ Disconnected",
                fg='#e74c3c'
            )

    def display_files(self, files):
        """Display list of files in listbox"""
        # Clear existing list
        self.file_listbox.delete(0, tk.END)
        
        # Store file data
        self.file_data = files
        
        if not files:
            self.file_listbox.insert(tk.END, "  (No files available)")
            return
        
        # Add each file
        for file_info in files:
            filename = file_info.get('filename', 'Unknown')
            size = self.format_file_size(file_info.get('size', 0))
            uploaded_at = file_info.get('uploaded_at', 'Unknown')
            
            # Format: "filename.txt (1.5 MB) - 2025-03-20 10:30"
            display_text = f"  {filename:<30} {size:>10}  |  {uploaded_at}"
            self.file_listbox.insert(tk.END, display_text)

    def add_file_to_list(self, file_info):
        """Add a single new file to list"""
        # Add to stored data
        self.file_data.append(file_info)
        
        # Remove "(No files available)" if present
        if self.file_listbox.size() == 1:
            first_item = self.file_listbox.get(0)
            if "(No files available)" in first_item:
                self.file_listbox.delete(0)
        
        filename = file_info.get('filename', 'Unknown')
        size = self.format_file_size(file_info.get('size', 0))
        uploaded_at = file_info.get('uploaded_at', 'Unknown')
        
        display_text = f"  {filename:<30} {size:>10}  |  {uploaded_at}"
        self.file_listbox.insert(tk.END, display_text)

    def format_file_size(self, size_bytes):
        """Convert bytes to human-readable format"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"

    # ========================================
    # FILE OPERATIONS
    # ========================================

    def refresh_file_list(self):
        """Fetch file list from server via HTTP"""
        try:
            print("Refreshing file list...")
            response = requests.get(f"{self.server_url}/files")
            
            if response.status_code == 200:
                data = response.json()
                files = data.get('files', [])
                self.display_files(files)
                print(f"Refreshed: {len(files)} files")
            else:
                messagebox.showerror("Error", "Failed to get file list")
                
        except Exception as e:
            print(f"Refresh error: {str(e)}")
            messagebox.showerror("Error", f"Failed to refresh:\n{str(e)}")

    def upload_file(self):
        """Upload file to server"""
        try:
            # Open file picker dialog
            filepath = filedialog.askopenfilename(
                title="Select File to Upload",
                filetypes=[
                    ("All Files", "*.*"),
                    ("Text Files", "*.txt"),
                    ("PDF Files", "*.pdf"),
                    ("Images", "*.png *.jpg *.jpeg"),
                    ("Documents", "*.doc *.docx")
                ]
            )
            
            # Check if user selected a file
            if not filepath:
                return  # User cancelled
            
            filename = os.path.basename(filepath)
            filesize = os.path.getsize(filepath)
            
            # Confirm upload
            confirm = messagebox.askyesno(
                "Confirm Upload",
                f"Upload this file?\n\n"
                f"{filename}\n"
                f"Size: {self.format_file_size(filesize)}"
            )
            
            if not confirm:
                return
            
            print(f"Uploading: {filename} ({self.format_file_size(filesize)})")
            
            # Upload file
            url = f"{self.server_url}/upload"
            
            with open(filepath, 'rb') as f:
                files = {'file': f}
                response = requests.post(url, files=files)
            
            if response.status_code == 200:
                print(f"Upload successful: {filename}")
                messagebox.showinfo(
                    "Success",
                    f"Uploaded successfully!\n\n"
                    f"{filename}\n"
                    f"All clients will be notified."
                )
                
            else:
                error_msg = response.json().get('error', 'Unknown error')
                print(f"Upload failed: {error_msg}")
                messagebox.showerror(
                    "Upload Failed",
                    f"Failed to upload file:\n{error_msg}"
                )
                
        except Exception as e:
            print(f"Upload error: {str(e)}")
            messagebox.showerror(
                "Error",
                f"Upload failed:\n{str(e)}"
            )

    def download_selected(self):
        """Download selected file"""
        # Get selected item
        selection = self.file_listbox.curselection()
        
        if not selection:
            messagebox.showwarning("Warning", "Please select a file first")
            return
        
        # Get index
        index = selection[0]
        
        # Check if valid file (not empty message)
        if not self.file_data or index >= len(self.file_data):
            messagebox.showwarning("Warning", "No valid file selected")
            return
        
        # Get filename from stored data
        file_info = self.file_data[index]
        filename = file_info.get('filename')
        
        try:
            print(f"Downloading: {filename}")
            
            # Download file
            url = f"{self.server_url}/download/{filename}"
            response = requests.get(url, stream=True)
            
            if response.status_code == 404:
                messagebox.showerror("Error", f"File '{filename}' not found on server")
                return
            
            if response.status_code != 200:
                messagebox.showerror("Error", f"Download failed: {response.status_code}")
                return
            
            # Save file
            filepath = os.path.join(self.download_folder, filename)
            
            with open(filepath, "wb") as f:
                for chunk in response.iter_content(1024):
                    if chunk:
                        f.write(chunk)
            
            print(f"Downloaded: {filename}")
            
            messagebox.showinfo(
                "Success",
                f"Downloaded: {filename}\n\n"
                f"Saved to:\n{os.path.abspath(self.download_folder)}"
            )
            
        except Exception as e:
            print(f"Download error: {str(e)}")
            messagebox.showerror("Download Error", f"Failed to download:\n{str(e)}")

    # ========================================
    # RUN
    # ========================================

    def run(self):
        """Start the application"""
        self.root.mainloop()


# ========================================
# MAIN ENTRY POINT
# ========================================

if __name__ == '__main__':
    print("LAN File Sharing Client Starting...")
    
    app = FileShareClient()
    app.run()