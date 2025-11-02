from flask import Flask, jsonify, request
from datetime import datetime
import random
from flask_socketio import SocketIO

app = Flask(__name__)
socketio = SocketIO(app)
pcs_data = []

def initialize_pcs():
    global pcs_data
    pcs_data = []
    
    for i in range(1, 21):
        if i <= 10:
            status = 'active'
        elif i <= 17:
            status = 'user'
        elif i <= 19:
            status = 'conflict'
        else:
            status = 'backup'

        pc = {
            'id': f'PC-{str(i).zfill(2)}',
            'status': status,
            'cpu': random.randint(20, 60),
            'ram': random.randint(30, 80),
            'disk': random.randint(15, 45),
            'last_updated': datetime.now().strftime('%H:%M:%S'),
            'position': i - 1, 
            'location': f'Row-{(i - 1) // 5 + 1}, Seat-{(i - 1) % 5 + 1}',
            'x': ((i - 1) % 5) * 2.5 - 5,  
            'y': 0,                         
            'z': -((i - 1) // 5) * 2.5      
        }
        pcs_data.append(pc)

initialize_pcs()

def emit_pc_update(pc_id=None):
    if pc_id:
        pc = next((p for p in pcs_data if p['id'] == pc_id), None)
        if pc:
            socketio.emit('pc_update', {'pc': pc})
    else:
        socketio.emit('pcs_refresh', {'pcs': pcs_data})


@app.route('/')
def replica_view():  
    return render_3d_template("Main 3D Lab", show_controls=False)

@app.route('/control')
def main_3d_view():  
    return render_3d_template("Replica View", show_controls=True)

from flask import Flask, render_template, jsonify, request
import time
import random
from datetime import datetime

app = Flask(__name__)

# In-memory database for lab assets
# This will simulate your lab's current state
lab_assets = {
    "comp_A1": {"id": "comp_A1", "type": "desktop", "position": {"x": -10, "y": 0, "z": -5}, "status": "active"},
    "comp_A2": {"id": "comp_A2", "type": "desktop", "position": {"x": -5, "y": 0, "z": -5}, "status": "inactive"},
    "comp_A3": {"id": "comp_A3", "type": "desktop", "position": {"x": 0, "y": 0, "z": -5}, "status": "active"},
    "comp_A4": {"id": "comp_A4", "type": "desktop", "position": {"x": 5, "y": 0, "z": -5}, "status": "maintenance"},
    "comp_A5": {"id": "comp_A5", "type": "desktop", "position": {"x": 10, "y": 0, "z": -5}, "status": "broken"},

    "comp_B1": {"id": "comp_B1", "type": "desktop", "position": {"x": -10, "y": 0, "z": 0}, "status": "inactive"},
    "comp_B2": {"id": "comp_B2", "type": "desktop", "position": {"x": -5, "y": 0, "z": 0}, "status": "active"},
    "comp_B3": {"id": "comp_B3", "type": "desktop", "position": {"x": 0, "y": 0, "z": 0}, "status": "inactive"},
    "comp_B4": {"id": "comp_B4", "type": "desktop", "position": {"x": 5, "y": 0, "z": 0}, "status": "active"},
    "comp_B5": {"id": "comp_B5", "type": "desktop", "position": {"x": 10, "y": 0, "z": 0}, "status": "maintenance"},

    "comp_C1": {"id": "comp_C1", "type": "desktop", "position": {"x": -10, "y": 0, "z": 5}, "status": "active"},
    "comp_C2": {"id": "comp_C2", "type": "desktop", "position": {"x": -5, "y": 0, "z": 5}, "status": "inactive"},
    "comp_C3": {"id": "comp_C3", "type": "desktop", "position": {"x": 0, "y": 0, "z": 5}, "status": "broken"},
    "comp_C4": {"id": "comp_C4", "type": "desktop", "position": {"x": 5, "y": 0, "z": 5}, "status": "active"},
    "comp_C5": {"id": "comp_C5", "type": "desktop", "position": {"x": 10, "y": 0, "z": 5}, "status": "inactive"},
}

def render_3d_template(title, show_controls):
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{title}</title>
        <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
        <style>
            body {{ margin: 0; overflow: hidden; font-family: 'Inter', sans-serif; }}
            canvas {{ display: block; width: 100vw; height: 100vh; }}
            #info-panel {{
                position: absolute;
                top: 20px;
                right: 20px; /* Changed from left: 20px; to right: 20px; */
                /* Enhanced colorful background with gradient */
                background: linear-gradient(135deg, rgba(30, 30, 40, 0.95), rgba(50, 50, 60, 0.95));
                color: #e0e0e0; /* Lighter text color for dark background */
                padding: 20px; /* Increased padding for more space */
                border-radius: 15px; /* More rounded corners */
                font-size: 16px; /* Slightly larger font */
                display: none; /* Hidden by default */
                max-width: 320px; /* Wider panel */
                word-wrap: break-word;
                box-shadow: 0 10px 25px rgba(0, 0, 0, 0.4); /* More prominent shadow */
                line-height: 1.7; /* Improved line spacing */
                border: 2px solid rgba(100, 100, 120, 0.5); /* More visible border */
                z-index: 1001;
                backdrop-filter: blur(5px); /* Subtle blur effect */
            }}
            #info-panel strong {{
                color: #87ceeb; /* Sky blue for labels */
                font-weight: 600; /* Slightly bolder labels */
            }}
            #info-panel .info-row {{
                margin-bottom: 8px; /* More spacing between info rows */
                padding-bottom: 5px;
                border-bottom: 1px dashed rgba(255, 255, 255, 0.1); /* Subtle dashed separator */
            }}
            #info-panel .info-row:last-child {{
                border-bottom: none; /* No border for the last row */
                margin-bottom: 0;
                padding-bottom: 0;
            }}
            #status-message {{
                position: absolute;
                bottom: 10px;
                left: 50%;
                transform: translateX(-50%);
                background: rgba(0, 0, 0, 0.7);
                color: white;
                padding: 8px 15px;
                border-radius: 5px;
                font-size: 12px;
                z-index: 1000;
            }}
            .status-success {{ background: rgba(40, 167, 69, 0.8); }}
            .status-error {{ background: rgba(220, 53, 69, 0.8); }}
            .status-button-container {{
                margin-top: 20px; /* More space above buttons */
                display: flex;
                flex-wrap: wrap;
                gap: 10px; /* More space between buttons */
                justify-content: center; /* Center buttons */
            }}
            .status-button {{
                background-color: #4a90e2; /* Default blue for buttons */
                color: white;
                border: none;
                padding: 10px 18px; /* Larger padding for buttons */
                border-radius: 8px; /* More rounded buttons */
                cursor: pointer;
                font-size: 14px; /* Slightly larger font for buttons */
                font-weight: 500;
                transition: background-color 0.3s ease, transform 0.2s ease, box-shadow 0.3s ease;
                box-shadow: 0 4px 8px rgba(0, 0, 0, 0.2);
                text-shadow: 1px 1px 2px rgba(0,0,0,0.3); /* Text shadow for readability */
            }}
            .status-button:hover {{
                opacity: 1;
                transform: translateY(-2px); /* More pronounced lift on hover */
                box-shadow: 0 6px 12px rgba(0, 0, 0, 0.3);
            }}
            .status-button:active {{
                transform: translateY(0);
                box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
            }}
            /* Specific status button colors */
            .status-button.active {{ background-color: #28a745; }} /* Green */
            .status-button.inactive {{ background-color: #6c757d; }} /* Gray */
            .status-button.maintenance {{ background-color: #ffc107; color: #333; }} /* Yellow */
            .status-button.broken {{ background-color: #dc3545; }} /* Red */
        </style>
    </head>
    <body>
        <div id="info-panel"></div>
        <div id="status-message">Loading lab data...</div>

        <script>
            // Global variables for Three.js scene
            let scene, camera, renderer;
            let isDragging = false;
            let previousMousePosition = {{ x: 0, y: 0 }};
            let labAssets = {{}}; // To store data fetched from Flask
            let raycaster = new THREE.Raycaster();
            let mouse = new THREE.Vector2();
            let INTERSECTED = null; // To keep track of the currently intersected object
            let originalMaterial = new Map(); // To store original materials for hover effect

            // Constants for object dimensions
            const deskWidth = 8;
            const deskDepth = 4;
            const deskHeight = 3;
            const monitorWidth = 2.5;
            const monitorHeight = 1.8;
            const monitorDepth = 0.3;
            const keyboardWidth = 2;
            const keyboardDepth = 0.8;
            const keyboardHeight = 0.1;
            const mouseRadius = 0.3;
            const mouseHeight = 0.2;

            // Function to update the status message on the screen
            function updateStatus(message, type = 'info') {{
                const statusDiv = document.getElementById('status-message');
                statusDiv.textContent = message;
                statusDiv.className = ''; // Clear previous classes
                if (type === 'success') {{
                    statusDiv.classList.add('status-success');
                }} else if (type === 'error') {{
                    statusDiv.classList.add('status-error');
                }}
                // Hide after a few seconds unless it's an error
                if (type !== 'error') {{
                    setTimeout(() => {{
                        statusDiv.style.display = 'none';
                    }}, 5000);
                }} else {{
                    statusDiv.style.display = 'block'; // Keep errors visible
                }}
            }}

            // Function to initialize the 3D scene
            async function init() {{ // Added async for fetchLabData
                // Scene
                scene = new THREE.Scene();
                scene.background = new THREE.Color(0xadd8e6); // Light blue background

                // Camera
                camera = new THREE.PerspectiveCamera(75, window.innerWidth / window.innerHeight, 0.1, 1000);
                camera.position.set(0, 10, 30); // Reverted camera position for an open space

                // Renderer
                renderer = new THREE.WebGLRenderer({{ antialias: true }});
                renderer.setSize(window.innerWidth, window.innerHeight);
                renderer.shadowMap.enabled = true; // Enable shadow maps for better visuals
                renderer.shadowMap.type = THREE.PCFSoftShadowMap; // Soft shadows
                document.body.appendChild(renderer.domElement);

                // Lighting
                const ambientLight = new THREE.AmbientLight(0x404040, 2); // Soft white light
                scene.add(ambientLight);

                const directionalLight = new THREE.DirectionalLight(0xffffff, 1);
                directionalLight.position.set(10, 20, 10); // Position of the light source
                directionalLight.castShadow = true;
                // Adjust shadow camera for better shadow quality
                directionalLight.shadow.mapSize.width = 2048;
                directionalLight.shadow.mapSize.height = 2048;
                directionalLight.shadow.camera.near = 0.5;
                directionalLight.shadow.camera.far = 100;
                directionalLight.shadow.camera.left = -50; // Adjust to cover the floor
                directionalLight.shadow.camera.right = 50;
                directionalLight.shadow.camera.top = 50;
                directionalLight.shadow.camera.bottom = -50;
                scene.add(directionalLight);

                // Add a subtle point light for more localized illumination (optional, but good for interactive elements)
                const pointLight = new THREE.PointLight(0xffffff, 0.5, 100);
                pointLight.position.set(0, 15, 0); // Position slightly above the lab
                pointLight.castShadow = true;
                scene.add(pointLight);

                // Create the floor
                createFloor();

                // Fetch lab data and then create lab elements
                await fetchLabData();
                createLabElements();

                // Event Listeners for mouse interaction (camera control, hover, and object picking)
                renderer.domElement.addEventListener('mousedown', onMouseDown);
                renderer.domElement.addEventListener('mousemove', onMouseMove); // Added for hover
                renderer.domElement.addEventListener('mouseup', onMouseUp);
                renderer.domElement.addEventListener('click', onClick); // For object picking
                window.addEventListener('resize', onWindowResize);
            }}

            // Function to create the floor (from user's original code, slightly adjusted material)
            function createFloor() {{
                const floorGeometry = new THREE.PlaneGeometry(100, 100);
                const floorMaterial = new THREE.MeshStandardMaterial({{ color: 0x808080, side: THREE.DoubleSide }});
                const floor = new THREE.Mesh(floorGeometry, floorMaterial);
                floor.rotation.x = Math.PI / 2; // Rotate to lie flat
                floor.receiveShadow = true;
                scene.add(floor);
            }}

            // Removed createRoom() and addLabDetails() functions

            // Function to fetch lab data from Flask backend
            async function fetchLabData() {{
                try {{
                    // Use an absolute URL for the fetch request
                    const response = await fetch('http://127.0.0.1:5000/api/lab_data');
                    if (!response.ok) {{
                        throw new Error(`HTTP error! status: ${{response.status}}`);
                    }}
                    labAssets = await response.json();
                    updateStatus('Lab data loaded successfully!', 'success');
                    console.log("Fetched Lab Data:", labAssets); // Log fetched data for debugging
                }} catch (error) {{
                    console.error("Could not fetch lab data:", error);
                    updateStatus('Error: Could not load lab data. Is the Flask server running?', 'error');
                    // Fallback to default if fetch fails
                    labAssets = {{
                        "default_comp_1": {{"id": "default_comp_1", "type": "desktop", "position": {{"x": -5, "y": 0, "z": -5}}, "status": "active"}},
                        "default_comp_2": {{"id": "default_comp_2", "type": "desktop", "position": {{"x": 5, "y": 0, "z": -5}}, "status": "inactive"}},
                    }};
                }}
            }}

            // Function to create computer lab elements based on fetched data
            function createLabElements() {{
                // Clear existing computers from scene if refreshing
                // Iterate in reverse to safely remove elements while iterating
                for (let i = scene.children.length - 1; i >= 0; i--) {{
                    const child = scene.children[i];
                    // Only remove computer assets (those with userData.isComputerAsset)
                    if (child.userData && child.userData.isComputerAsset) {{
                        scene.remove(child);
                    }}
                }}
                originalMaterial.clear(); // Clear stored materials for new elements

                for (const compId in labAssets) {{
                    const data = labAssets[compId];
                    const xPos = data.position.x;
                    const zPos = data.position.z;
                    const yPosBase = data.position.y; // Base Y position (floor level)

                    // Determine monitor screen color based on status
                    let monitorScreenColor;
                    switch(data.status) {{
                        case 'active':
                            monitorScreenColor = 0x00ff00; // Bright Green for active
                            break;
                        case 'inactive':
                            monitorScreenColor = 0x4682b4; // Steel Blue for inactive
                            break;
                        case 'maintenance':
                            monitorScreenColor = 0xffff00; // Yellow for maintenance
                            break;
                        case 'broken':
                            monitorScreenColor = 0x000000; // Pure Black for broken
                            break;
                        default:
                            monitorScreenColor = 0x4682b4; // Default Steel Blue
                    }}

                    // Desk
                    const deskGeometry = new THREE.BoxGeometry(deskWidth, deskHeight, deskDepth);
                    const deskMaterial = new THREE.MeshStandardMaterial({{ color: 0x8b4513 }}); // SaddleBrown
                    const desk = new THREE.Mesh(deskGeometry, deskMaterial);
                    desk.position.set(xPos, yPosBase + deskHeight / 2, zPos);
                    desk.castShadow = true;
                    desk.receiveShadow = true;
                    desk.userData = {{ isComputerAsset: true, compId: compId, type: 'desk' }}; // Store custom data
                    scene.add(desk);
                    originalMaterial.set(desk, desk.material); // Store original material

                    // Monitor Body
                    const monitorBodyGeometry = new THREE.BoxGeometry(monitorWidth, monitorHeight, monitorDepth);
                    const monitorBodyMaterial = new THREE.MeshStandardMaterial({{ color: 0x333333 }}); // Dark gray
                    const monitorBody = new THREE.Mesh(monitorBodyGeometry, monitorBodyMaterial);
                    monitorBody.position.set(xPos, yPosBase + deskHeight + monitorHeight / 2 + 0.5, zPos - deskDepth / 2 + monitorDepth / 2 + 0.5);
                    monitorBody.castShadow = true;
                    monitorBody.userData = {{ isComputerAsset: true, compId: compId, type: 'monitor_body' }};
                    scene.add(monitorBody);
                    originalMaterial.set(monitorBody, monitorBody.material);

                    // Monitor Screen (a slightly smaller, colored plane on the front of the monitor body)
                    const monitorScreenGeometry = new THREE.PlaneGeometry(monitorWidth * 0.9, monitorHeight * 0.9);
                    const monitorScreenMaterial = new THREE.MeshBasicMaterial({{ color: monitorScreenColor, side: THREE.FrontSide }});
                    const monitorScreen = new THREE.Mesh(monitorScreenGeometry, monitorScreenMaterial);
                    monitorScreen.position.set(xPos, yPosBase + deskHeight + monitorHeight / 2 + 0.5, zPos - deskDepth / 2 + monitorDepth / 2 + 0.5 + 0.06); // Slightly in front of body
                    monitorScreen.userData = {{ isComputerAsset: true, compId: compId, type: 'monitor_screen' }}; // Tag as part of computer asset
                    scene.add(monitorScreen);
                    originalMaterial.set(monitorScreen, monitorScreen.material);


                    // Keyboard
                    const keyboardGeometry = new THREE.BoxGeometry(keyboardWidth, keyboardHeight, keyboardDepth);
                    const keyboardMaterial = new THREE.MeshStandardMaterial({{ color: 0x555555 }}); // Gray
                    const keyboard = new THREE.Mesh(keyboardGeometry, keyboardMaterial);
                    keyboard.position.set(xPos, yPosBase + deskHeight + keyboardHeight / 2 + 0.1, zPos + deskDepth / 2 - keyboardDepth / 2 - 0.5);
                    keyboard.castShadow = true;
                    keyboard.userData = {{ isComputerAsset: true, compId: compId, type: 'keyboard' }};
                    scene.add(keyboard);
                    originalMaterial.set(keyboard, keyboard.material);

                    // Mouse
                    const mouseGeometry = new THREE.CylinderGeometry(mouseRadius, mouseRadius, mouseHeight, 32);
                    const mouseMaterial = new THREE.MeshStandardMaterial({{ color: 0x777777 }}); // Light gray
                    const mouse = new THREE.Mesh(mouseGeometry, mouseMaterial);
                    mouse.position.set(xPos + keyboardWidth / 2 + mouseRadius, yPosBase + deskHeight + mouseHeight / 2 + 0.1, zPos + deskDepth / 2 - mouseRadius - 0.5);
                    mouse.castShadow = true;
                    mouse.userData = {{ isComputerAsset: true, compId: compId, type: 'mouse' }};
                    scene.add(mouse);
                    originalMaterial.set(mouse, mouse.material);
                }}
            }}

            // Function to send status update to Flask backend
            async function sendStatusUpdate(compId, newStatus) {{
                try {{
                    const response = await fetch('http://127.0.0.1:5000/api/update_computer_status', {{
                        method: 'POST',
                        headers: {{
                            'Content-Type': 'application/json'
                        }},
                        body: JSON.stringify({{ compId: compId, newStatus: newStatus }})
                    }});

                    if (!response.ok) {{
                        throw new Error(`HTTP error! status: ${{response.status}}`);
                    }}
                    const result = await response.json();
                    if (result.success) {{
                        updateStatus(result.message, 'success');
                        // Re-fetch data and re-create elements to reflect the change
                        await fetchLabData();
                        createLabElements();
                        // Re-display info panel for the clicked computer with updated status
                        displayComputerInfo(compId);
                    }} else {{
                        updateStatus(`Failed to update status: ${{result.message}}`, 'error');
                    }}
                }} catch (error) {{
                    console.error("Error updating computer status:", error);
                    updateStatus(`Error updating status: ${{error.message}}`, 'error');
                }}
            }}

            // Function to display computer info and status buttons
            function displayComputerInfo(compId) {{
                const infoPanel = document.getElementById('info-panel');
                const compData = labAssets[compId];

                if (compData) {{
                    let buttonsHtml = '';
                    // Only show relevant buttons based on current status
                    if (compData.status === 'inactive' || compData.status === 'broken' || compData.status === 'maintenance') {{
                        buttonsHtml += `<button class="status-button active" onclick="sendStatusUpdate('${{compId}}', 'active')">Turn On</button>`;
                    }}
                    if (compData.status === 'active') {{
                        buttonsHtml += `<button class="status-button inactive" onclick="sendStatusUpdate('${{compId}}', 'inactive')">Turn Off</button>`;
                    }}
                    buttonsHtml += `<button class="status-button maintenance" onclick="sendStatusUpdate('${{compId}}', 'maintenance')">Maintenance</button>`;
                    buttonsHtml += `<button class="status-button broken" onclick="sendStatusUpdate('${{compId}}', 'broken')">Mark Broken</button>`;


                    infoPanel.innerHTML = `
                        <div class="info-row"><strong>Computer ID:</strong> ${{compData.id}}</div>
                        <div class="info-row"><strong>Type:</strong> ${{compData.type}}</div>
                        <div class="info-row"><strong>Position:</strong> X: ${{compData.position.x}}, Z: ${{compData.position.z}}</div>
                        <div class="info-row"><strong>Status:</strong> <span style="font-weight: bold; color: ${{getMonitorScreenColor(compData.status)}}">${{compData.status.toUpperCase()}}</span></div>
                        <div class="status-button-container">${{buttonsHtml}}</div>
                    `;
                    infoPanel.style.display = 'block';
                }}
            }}

            // Helper to get color for status display in info panel
            function getMonitorScreenColor(status) {{
                switch(status) {{
                    case 'active': return '#00ff00'; // Green
                    case 'inactive': return '#4682b4'; // Steel Blue
                    case 'maintenance': return '#ffff00'; // Yellow
                    case 'broken': return '#000000'; // Black
                    default: return '#4682b4'; // Default Steel Blue
                }}
            }}


            // Animation loop
            function animate() {{
                requestAnimationFrame(animate);
                renderer.render(scene, camera);
            }}

            // Handle window resize
            function onWindowResize() {{
                camera.aspect = window.innerWidth / window.innerHeight;
                camera.updateProjectionMatrix();
                renderer.setSize(window.innerWidth, window.innerHeight);
            }}

            // Mouse interaction for camera rotation
            function onMouseDown(event) {{
                isDragging = true;
                previousMousePosition.x = event.clientX;
                previousMousePosition.y = event.clientY;
            }}

            function onMouseMove(event) {{
                // If dragging, rotate the scene
                if (isDragging) {{
                    const deltaX = event.clientX - previousMousePosition.x;
                    const deltaY = event.clientY - previousMousePosition.y;

                    // Rotate around the Y-axis (horizontal movement)
                    scene.rotation.y += deltaX * 0.005;

                    // Rotate around the X-axis (vertical movement - limit to avoid flipping)
                    const newRotationX = scene.rotation.x + deltaY * 0.005;
                    scene.rotation.x = Math.max(-Math.PI / 2, Math.min(Math.PI / 2, newRotationX));

                    previousMousePosition.x = event.clientX;
                    previousMousePosition.y = event.clientY;
                    return; // Exit function after handling rotation
                }}

                // If not dragging, handle hover effect
                mouse.x = (event.clientX / window.innerWidth) * 2 - 1;
                mouse.y = - (event.clientY / window.innerHeight) * 2 + 1;

                raycaster.setFromCamera(mouse, camera);
                const intersects = raycaster.intersectObjects(scene.children, true);

                let foundComputerPart = null;
                for (let i = 0; i < intersects.length; i++) {{
                    if (intersects[i].object.userData && intersects[i].object.userData.isComputerAsset) {{
                        foundComputerPart = intersects[i].object;
                        break;
                    }}
                }}

                if (foundComputerPart) {{
                    if (INTERSECTED != foundComputerPart) {{
                        if (INTERSECTED) {{
                            // Restore original material of the previously intersected object
                            INTERSECTED.material = originalMaterial.get(INTERSECTED);
                        }}
                        INTERSECTED = foundComputerPart;
                        // Store original material before changing
                        if (!originalMaterial.has(INTERSECTED)) {{
                            originalMaterial.set(INTERSECTED, INTERSECTED.material);
                        }}
                        // Apply highlight material
                        if (INTERSECTED.userData.type === 'monitor_screen') {{
                             INTERSECTED.material = new THREE.MeshBasicMaterial({{ color: 0x00ffff }}); // Basic material for screen
                        }} else {{
                            INTERSECTED.material = new THREE.MeshStandardMaterial({{ color: 0x00ffff }}); // Cyan highlight
                        }}
                    }}
                }} else {{
                    if (INTERSECTED) {{
                        // Restore original material if mouse leaves object
                        INTERSECTED.material = originalMaterial.get(INTERSECTED);
                        INTERSECTED = null;
                    }}
                }}
            }}

            function onMouseUp() {{
                isDragging = false;
            }}

            // Click event for object picking (accessing computers)
            function onClick(event) {{
                // Calculate mouse position in normalized device coordinates (-1 to +1)
                mouse.x = (event.clientX / window.innerWidth) * 2 - 1;
                mouse.y = - (event.clientY / window.innerHeight) * 2 + 1;

                // Update the picking ray with the camera and mouse position
                raycaster.setFromCamera(mouse, camera);

                // Calculate objects intersecting the picking ray
                const intersects = raycaster.intersectObjects(scene.children, true); // true for recursive check

                const infoPanel = document.getElementById('info-panel');
                infoPanel.style.display = 'none'; // Hide by default

                if (intersects.length > 0) {{
                    // Find the first intersected object that is part of a computer asset
                    let targetObject = null;
                    for (let i = 0; i < intersects.length; i++) {{
                        if (intersects[i].object.userData && intersects[i].object.userData.isComputerAsset) {{
                            targetObject = intersects[i].object;
                            break;
                        }}
                    }}

                    if (targetObject) {{
                        const compId = targetObject.userData.compId;
                        displayComputerInfo(compId); // Call the new function to display info and buttons

                        if (INTERSECTED) {{
                            INTERSECTED.material = originalMaterial.get(INTERSECTED);
                            INTERSECTED = null;
                        }}
                    }}
                }}
            }}

            // Initialize the scene when the window loads
            window.onload = function() {{
                init();
                animate();
            }};
        </script>
    </body>
    </html>
    """
# Flask Routes
@app.route('/')
def index():
    return render_3d_template("3D Computer Lab Digital Twin", show_controls=False)

@app.route('/api/lab_data')
def get_lab_data():
    """Returns the current state of lab assets."""
    return jsonify(lab_assets)

@app.route('/api/update_computer_status', methods=['POST'])
def update_computer_status():
    """Updates the status of a specific computer."""
    data = request.get_json()
    comp_id = data.get('compId')
    new_status = data.get('newStatus')

    if comp_id in lab_assets:
        lab_assets[comp_id]['status'] = new_status
        print(f"Updated {comp_id} status to {new_status}")
        return jsonify({"success": True, "message": f"Computer {comp_id} status updated to {new_status}"})
    else:
        return jsonify({"success": False, "message": "Computer not found"}), 404

if __name__ == '__main__':
    app.run(debug=True) # debug=True allows for automatic reloading on code changes
@app.route('/api/pcs', methods=['GET'])
def get_pcs():
    return jsonify(pcs_data)

@app.route('/api/pcs/refresh', methods=['POST'])
def refresh_pcs():
    try:
        for pc in pcs_data:
            if pc['status'] != 'backup':
                pc['cpu'] = random.randint(20, 80)
                pc['ram'] = random.randint(20, 90)
                pc['disk'] = random.randint(15, 55)
            pc['last_updated'] = datetime.now().strftime('%H:%M:%S')
        emit_pc_update()
        return jsonify({'success': True, 'message': 'PC data refreshed', 'pcs': pcs_data})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/pcs/<pc_id>/action', methods=['POST'])
def pc_action(pc_id):
    data = request.get_json()
    action = data.get('action')

    pc = next((p for p in pcs_data if p['id'] == pc_id), None)
    if not pc:
        return jsonify({'success': False, 'message': 'PC not found'}), 404

    try:
        if action == 'restart':
            pc.update({
                'status': 'active',
                'cpu': random.randint(10, 40),
                'ram': random.randint(20, 60),
                'disk': random.randint(10, 30)
            })
            message = f'{pc_id} restarted'
        elif action == 'shutdown':
            pc.update({
                'cpu': 0,
                'ram': 0,
                'disk': 0,
                'status': 'active' if pc['status'] in ['user', 'conflict'] else pc['status']
            })
            message = f'{pc_id} shutdown'
        elif action == 'resolve' and pc['status'] == 'conflict':
            pc.update({
                'status': 'active',
                'cpu': random.randint(10, 40),
                'ram': random.randint(20, 60),
                'disk': random.randint(10, 30)
            })
            message = f'{pc_id} conflict resolved'
        elif action == 'assign' and pc['status'] == 'active':
            pc.update({
                'status': 'user',
                'cpu': random.randint(40, 80),
                'ram': random.randint(50, 90),
                'disk': random.randint(20, 50)
            })
            message = f'{pc_id} assigned to user'
        elif action == 'release' and pc['status'] == 'user':
            pc.update({
                'status': 'active',
                'cpu': random.randint(10, 40),
                'ram': random.randint(20, 60),
                'disk': random.randint(10, 30)
            })
            message = f'{pc_id} released'
        else:
            return jsonify({'success': False, 'message': 'Invalid action'}), 400

        pc['last_updated'] = datetime.now().strftime('%H:%M:%S')
        emit_pc_update(pc_id)
        return jsonify({'success': True, 'message': message, 'pc': pc})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

if __name__ == '__main__':
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)