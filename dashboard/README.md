# DynoRL Real-time Dashboard

A beautiful, modern dashboard for monitoring DynoRL training in real-time.

## Features

🎯 **Real-time Monitoring**

- Live training metrics and progress
- Service scaling visualization
- AI agent action tracking
- Performance analytics

📊 **Interactive Charts**

- Learning curve visualization
- Resource utilization tracking
- Cost optimization metrics
- Energy efficiency monitoring

🎮 **Live Controls**

- Start/stop/pause training
- Adjust training parameters
- Real-time configuration updates

## Quick Start

### Option 1: Run with Dashboard (Recommended)

```bash
# From the project root
python run_demo_with_dashboard.py
```

### Option 2: Run Dashboard Separately

```bash
# Terminal 1: Start dashboard
cd dashboard
python server.py

# Terminal 2: Run demo
python -m demo.run_demo --duration 1800 --workload burst
```

### Option 3: Just View Dashboard

```bash
cd dashboard
python server.py
# Open http://localhost:8000 in your browser
```

## Dashboard Features

### 🎯 Key Metrics

- **Training Episodes**: Current episode count
- **Average Reward**: Recent performance
- **SLO Violations**: Service level objective violations
- **Energy Consumption**: Real-time energy usage

### 📊 Service Monitoring

- **Frontend**: Web application scaling
- **Backend**: API service management
- **Database**: Data layer optimization
- **Cache**: Caching layer performance

### 🤖 AI Agent Actions

- **Scale Up**: Increasing replicas
- **Scale Down**: Decreasing replicas
- **No Action**: Maintaining current state
- **Action Timeline**: Recent decisions

### 📈 Performance Analytics

- **Resource Utilization**: CPU, Memory, Network
- **Cost Optimization**: Infrastructure costs
- **Energy Efficiency**: Power consumption trends

## API Endpoints

- `GET /` - Dashboard interface
- `GET /api/status` - Current state
- `POST /api/start` - Start training
- `POST /api/stop` - Stop training
- `POST /api/reset` - Reset state
- `WebSocket /ws` - Real-time updates

## Technology Stack

- **Frontend**: HTML5, CSS3, JavaScript (ES6+)
- **Charts**: Chart.js
- **Backend**: FastAPI, WebSockets
- **Styling**: Modern CSS with CSS Grid/Flexbox
- **Icons**: Font Awesome

## Browser Compatibility

- Chrome 80+
- Firefox 75+
- Safari 13+
- Edge 80+

## Presentation Mode

Perfect for demonstrations and presentations:

- Clean, professional interface
- Real-time data updates
- Interactive controls
- Responsive design
- Dark theme optimized

## Troubleshooting

### Dashboard not loading?

1. Check if port 8000 is available
2. Ensure all dependencies are installed
3. Try refreshing the browser

### WebSocket connection issues?

1. Check browser console for errors
2. Ensure firewall allows port 8000
3. Try disabling browser extensions

### Demo not connecting?

1. Verify demo is running
2. Check network connectivity
3. Restart both dashboard and demo

## Development

To modify the dashboard:

1. Edit HTML in `index.html`
2. Update styles in `style.css`
3. Modify JavaScript in `app.js`
4. Update backend in `server.py`

The dashboard automatically reloads when files change.


