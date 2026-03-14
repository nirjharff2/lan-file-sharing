from flask import Flask, request, jsonify, send_from_directory
from flask_socketio import SocketIO, emit
import os
from datetime import datetime

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app.config['UPLOAD_FOLDER'] = os.path.join(BASE_DIR, 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max

socketio = SocketIO(app, cors_allowed_origins="*")

# Global storage
connected_clients = []
file_history = []


# WebSocket Events

@socketio.on('connect')
def handle_connect():
    client_id = request.sid
    connected_clients.append(client_id)
    print(f"Client connected: {client_id}")
    print(f"Total clients: {len(connected_clients)}")
    
    # Send connection confirmation
    emit('connection_response', {
        'status': 'connected',
        'message': 'Successfully connected to server'
    })
    
    # Send existing file history to new client
    emit('file_history', {'files': file_history})

@socketio.on('disconnect')
def handle_disconnect():
    client_id = request.sid
    if client_id in connected_clients:
        connected_clients.remove(client_id)
    print(f"Client disconnected: {client_id}")
    print(f"Total clients: {len(connected_clients)}")

# ========================================
# HTTP Routes
# ========================================

@app.route('/')
def index():
    """Server status endpoint"""
    return jsonify({
        'status': 'Server running',
        'connected_clients': len(connected_clients),
        'total_files': len(file_history),
        'upload_folder': os.path.abspath(app.config['UPLOAD_FOLDER'])
    })

@app.route('/upload', methods=['POST'])
def upload_file():
    """Handle file upload"""
    try:
        # Validate file exists in request
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        
        # Validate filename
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        # Save file
        filename = file.filename
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        print(f"Saving to: {os.path.abspath(filepath)}")
        file.save(filepath)
        
        # Verify file saved
        if not os.path.exists(filepath):
            raise Exception(f"File failed to save: {filepath}")
        
        # Get file info
        file_size = os.path.getsize(filepath)
        file_info = {
            'filename': filename,
            'size': file_size,
            'uploaded_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        # Add to history
        file_history.append(file_info)
        
        # Broadcast to all connected clients
        socketio.emit('new_file', file_info, namespace='/')
        
        print(f"File uploaded: {filename} ({file_size} bytes)")
        
        return jsonify({
            'message': 'File uploaded successfully',
            'file': file_info
        }), 200
        
    except Exception as e:
        print(f"Upload error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/download/<filename>')
def download_file(filename):
    """Handle file download"""
    try:
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        # Check if file exists
        if not os.path.exists(filepath):
            print(f"File not found: {filename}")
            return jsonify({'error': f'File "{filename}" not found'}), 404
        
        print(f"📥 Downloading: {filename}")
        
        return send_from_directory(
            app.config['UPLOAD_FOLDER'], 
            filename,
            as_attachment=True
        )
        
    except Exception as e:
        print(f"Download error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/files')
def list_files():
    """Get list of all uploaded files"""
    return jsonify({
        'files': file_history,
        'count': len(file_history)
    })

@app.route('/debug/routes')
def list_routes():
    """Debug: Show all available routes"""
    routes = []
    for rule in app.url_map.iter_rules():
        routes.append({
            'endpoint': rule.endpoint,
            'methods': sorted(list(rule.methods)),
            'path': str(rule.rule)
        })
    return jsonify(routes)

# ========================================
# Main Entry Point
# ========================================

if __name__ == '__main__':
    # Create upload folder if it doesn't exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    print("🚀 LAN File Sharing Server Starting...")
    print("=" * 70)
    print(f"Upload folder: {os.path.abspath(app.config['UPLOAD_FOLDER'])}")
    print(f"Server URL: http://localhost:5000")
    print(f"Debug routes: http://localhost:5000/debug/routes")
    
    # Start server
    socketio.run(app, host='0.0.0.0', port=5000, debug=True, allow_unsafe_werkzeug=True)