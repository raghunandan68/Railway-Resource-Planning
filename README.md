# 🚂 Railway Resource Planning System

A simple, easy-to-understand application that helps railway planners make better decisions using data and predictions.

## 🎯 What It Does

This application helps answer questions like:
- 📊 How many passengers will travel tomorrow?
- 🚂 Should we add more coaches on this route?
- ⏰ When are peak hours for this route?
- 👥 Which routes are overcrowded?

## 🚀 Quick Setup (2 minutes)

```bash
# 1. Clone and setup
git clone <your-repo>
cd railway-simple
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 2. Install packages
pip install -r requirements.txt

# 3. Run the app
streamlit run app.py

# 4. Open browser
# Visit http://localhost:8501
```

## 📁 Project Structure

```
railway-simple/
├── README.md              # You are here!
├── requirements.txt       # What packages to install
├── app.py                 # Main web app (everything here!)
├── sample_data.csv        # Example data to play with
└── .gitignore             # Git ignore rules
```

That's it! Just **1 main Python file** for the entire app.

## 💡 How to Use

### 1. Load Your Data
   - Use the sample data OR
   - Upload your own CSV file with columns:
     - `train_id`, `route`, `datetime`, `passenger_count`, `num_coaches`

### 2. Explore the Dashboard
   - **Overview**: See total passengers and key numbers
   - **Analysis**: Understand patterns by hour, day, route
   - **Forecast**: See predictions for next 7 days
   - **Recommendations**: Get suggestions for more coaches

### 3. Make Decisions
   - If a route is overcrowded → add more coaches
   - If peak hours are clear → schedule more trains then
   - If occupancy is low → consolidate trains

## 📊 Data Format

Create a CSV with this structure:

```csv
train_id,route,datetime,passenger_count,num_coaches
TR001,Mumbai-Delhi,2024-01-01 08:00:00,425,4
TR002,Delhi-Bangalore,2024-01-01 09:30:00,380,3
TR003,Mumbai-Delhi,2024-01-01 14:00:00,500,5
```

**Required columns:**
- `train_id` - Train identifier (TR001, TR002, etc.)
- `route` - Route name (Mumbai-Delhi, etc.)
- `datetime` - Date and time of journey
- `passenger_count` - Number of passengers
- `num_coaches` - Number of coaches/cars

**Optional columns:**
- `delay_mins` - Delay in minutes (default: 0)

## 🔍 Understanding the Code

### Main Features

**1. Data Loading**
```python
# Reads CSV file and validates it
df = load_data('sample_data.csv')
```

**2. Analysis**
```python
# Shows trends, patterns, peak hours
hourly_avg = df.groupby('hour')['passenger_count'].mean()
```

**3. Forecasting**
```python
# Predicts next 7 days using simple linear regression
# No complex math, just: past + trend = future
```

**4. Recommendations**
```python
# Suggests: if occupancy > 85%, add more coaches
# Simple logic, easy to understand
```

## 🛠️ Technologies

- **Streamlit** - Makes it easy to create web dashboards
- **Pandas** - Handles data (like Excel in Python)
- **NumPy** - Does math operations fast
- **Scikit-learn** - Simple machine learning predictions
- **Plotly** - Creates interactive charts

## 📈 Example Output

**Occupancy Analysis:**
```
Route: Mumbai-Delhi
- Average occupancy: 82%
- Status: ⚠️ High (needs attention)
- Recommendation: Add 1 more coach
```

**Forecast for Next 7 Days:**
```
Date         Predicted Passengers
2024-01-15   425 passengers
2024-01-16   430 passengers  
2024-01-17   420 passengers
```

## ❓ FAQ

**Q: Do I need to code?**
A: No! Just run the app and use the dashboard.

**Q: Can I modify it?**
A: Yes! The code is simple and well-commented. Easy to change.

**Q: What if I have 1 year of data?**
A: Works great! The more data, the better the predictions.

**Q: Can I use my own data?**
A: Yes! Upload any CSV with the required columns.

## 🐛 Troubleshooting

**"Port 8501 already in use"**
```bash
streamlit run app.py --server.port 8502
```

**"Module not found error"**
```bash
pip install -r requirements.txt
```

**"Data loading fails"**
- Check CSV has all required columns
- Check date format is YYYY-MM-DD HH:MM:SS
- Check no empty rows

## 📚 Learning Path

1. **Day 1**: Read this README + run the app with sample data
2. **Day 2**: Upload your own data
3. **Day 3**: Understand the recommendations
4. **Day 4**: Try changing settings in the code
5. **Day 5**: Share with your team!

## 🎓 Code Structure (app.py)

```
1. Imports (what we need)
2. Settings (customizable numbers)
3. Load Data (read CSV)
4. Helper Functions (do common tasks)
5. Main App (web interface)
   - Overview tab
   - Analysis tab
   - Forecast tab
   - Recommendations tab
```

Each section is clearly marked with comments.

## 💬 Questions or Feedback?

- Check the comments in app.py
- Look at sample_data.csv for data format
- Try modifying settings at the top of app.py

## 📝 License

MIT - Free to use and modify!

---

**Happy planning! 🚂**

Built to make railway planning simple and understandable for everyone.
