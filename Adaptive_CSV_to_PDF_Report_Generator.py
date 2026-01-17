import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from fpdf import FPDF
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
from email import encoders
import schedule
import time
from datetime import datetime
import os
import numpy as np
import warnings
import sys
warnings.filterwarnings('ignore')

# Set style for charts
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (10, 6)
plt.rcParams['font.size'] = 12

class ReportGenerator:
    def __init__(self, data_file='sample_data.csv'):
        """Initialize the report generator with data file"""
        self.data_file = data_file
        self.output_dir = 'reports'
        self.chart_dir = 'charts'
        
        # Create output directories if they don't exist
        for directory in [self.output_dir, self.chart_dir]:
            if not os.path.exists(directory):
                os.makedirs(directory)
    
    def load_data(self):
        """Load data from CSV file with enhanced error handling"""
        try:
            # Try different encodings
            encodings = ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252']
            df = None
            
            for encoding in encodings:
                try:
                    df = pd.read_csv(self.data_file, encoding=encoding)
                    print(f"✓ Data loaded successfully with {encoding} encoding: {len(df)} rows")
                    break
                except UnicodeDecodeError:
                    continue
            
            if df is None:
                df = pd.read_csv(self.data_file, encoding='utf-8', errors='ignore')
                print(f"✓ Data loaded with encoding errors ignored: {len(df)} rows")
            
            print(f"✓ Columns found: {', '.join(df.columns.tolist())}")
            print(f"✓ Data types:\n{df.dtypes}")
            
            # Display sample of data
            print(f"\n✓ First few rows:")
            print(df.head())
            
            return df
        except FileNotFoundError:
            print(f"✗ File not found: {self.data_file}")
            print("Creating sample data...")
            return self.create_sample_data()
        except Exception as e:
            print(f"✗ Error loading data: {str(e)}")
            return self.create_sample_data()
    
    def detect_column_mapping(self, df):
        """Enhanced column detection with more keywords and data type analysis"""
        columns = df.columns.tolist()
        mapping = {}
        
        print("\n" + "="*60)
        print("COLUMN ANALYSIS & MAPPING")
        print("="*60)
        
        # Enhanced date column detection
        date_keywords = ['date', 'time', 'day', 'month', 'year', 'period', 'timestamp', 
                        'datetime', 'created', 'modified', 'recorded', 'observed']
        
        for col in columns:
            col_lower = col.lower()
            if any(keyword in col_lower for keyword in date_keywords):
                try:
                    # Try to convert to datetime
                    df[col] = pd.to_datetime(df[col], errors='coerce')
                    if df[col].notna().sum() > 0:  # If at least some values converted
                        mapping['date'] = col
                        print(f"   [Date] Column detected: '{col}'")
                        break
                except:
                    continue
        
        # Enhanced category column detection
        category_keywords = ['product', 'category', 'item', 'name', 'type', 'department', 
                           'region', 'organization', 'company', 'customer', 'client',
                           'branch', 'location', 'city', 'country', 'state', 'zone',
                           'team', 'employee', 'staff', 'user', 'vendor', 'supplier']
        
        # First check for text columns with low cardinality (likely categories)
        text_cols = df.select_dtypes(include=['object']).columns.tolist()
        for col in text_cols:
            unique_ratio = df[col].nunique() / len(df)
            if unique_ratio < 0.5:  # If less than 50% unique values
                mapping['category'] = col
                print(f"   [Category] Column detected: '{col}' ({df[col].nunique()} unique values)")
                break
        
        # If no low-cardinality text column found, use keyword matching
        if 'category' not in mapping:
            for col in text_cols:
                if any(keyword in col.lower() for keyword in category_keywords):
                    mapping['category'] = col
                    print(f"   [Category] Column detected: '{col}' (keyword match)")
                    break
        
        # Get numeric columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        print(f"   [Numeric] Columns found: {numeric_cols}")
        
        # Detect metrics (sales, revenue, counts, etc.)
        metric_mapping = {
            'sales': ['sales', 'quantity', 'units', 'count', 'volume', 'amount', 
                     'qty', 'total_sales', 'units_sold'],
            'revenue': ['revenue', 'price', 'total', 'income', 'earnings', 'profit',
                       'cost', 'value', 'amount', 'revenue_amount', 'profit_amount'],
            'target': ['target', 'goal', 'budget', 'forecast', 'expected', 'quota'],
            'growth': ['growth', 'change', 'delta', 'difference', 'variance']
        }
        
        assigned_cols = []
        for metric_type, keywords in metric_mapping.items():
            for col in numeric_cols:
                if col not in assigned_cols and any(keyword in col.lower() for keyword in keywords):
                    mapping[metric_type] = col
                    assigned_cols.append(col)
                    print(f"   [{metric_type.title()}] Column detected: '{col}'")
                    break
        
        # Assign remaining numeric columns
        remaining_numeric = [col for col in numeric_cols if col not in assigned_cols]
        
        if 'sales' not in mapping and remaining_numeric:
            mapping['sales'] = remaining_numeric[0]
            print(f"   [Sales] Column (fallback): '{remaining_numeric[0]}'")
            remaining_numeric = remaining_numeric[1:]
        
        if 'revenue' not in mapping and remaining_numeric:
            mapping['revenue'] = remaining_numeric[0]
            print(f"   [Revenue] Column (fallback): '{remaining_numeric[0]}'")
            remaining_numeric = remaining_numeric[1:]
        
        # Store all remaining numeric columns for additional analysis
        mapping['additional_numeric'] = remaining_numeric
        
        # Check for missing values
        print(f"\n   [Missing Values] Check:")
        missing_data = df.isnull().sum()
        missing_found = False
        for col, missing_count in missing_data.items():
            if missing_count > 0:
                missing_found = True
                print(f"     '{col}': {missing_count} missing values ({missing_count/len(df)*100:.1f}%)")
        if not missing_found:
            print("     No missing values found")
        
        return mapping
    
    def create_sample_data(self):
        """Create sample data with multiple scenarios for testing"""
        print("\nCreating sample data with multiple scenarios...")
        
        # Scenario 1: Sales data
        sales_data = {
            'Transaction_Date': pd.date_range(start='2024-01-01', periods=100, freq='D'),
            'Product_Category': np.random.choice(['Electronics', 'Clothing', 'Home', 'Books', 'Sports'], 100),
            'Region': np.random.choice(['North', 'South', 'East', 'West'], 100),
            'Units_Sold': np.random.randint(10, 500, 100),
            'Revenue_Amount': np.random.randint(1000, 50000, 100),
            'Profit': np.random.randint(100, 5000, 100),
            'Customer_Rating': np.random.uniform(1, 5, 100).round(1)
        }
        
        df = pd.DataFrame(sales_data)
        df.to_csv('sample_data.csv', index=False)
        print(f"✓ Sample data created: sample_data.csv with {len(df)} records")
        return df
    
    def generate_charts(self, df, col_mapping):
        """Generate multiple types of charts based on available data"""
        chart_files = []
        
        date_col = col_mapping.get('date')
        category_col = col_mapping.get('category')
        sales_col = col_mapping.get('sales')
        revenue_col = col_mapping.get('revenue')
        additional_numeric = col_mapping.get('additional_numeric', [])
        
        all_numeric_cols = []
        if sales_col: all_numeric_cols.append(sales_col)
        if revenue_col: all_numeric_cols.append(revenue_col)
        all_numeric_cols.extend(additional_numeric)
        
        print("\n" + "="*60)
        print("CHART GENERATION")
        print("="*60)
        
        # 1. Time Series Charts (if date column exists)
        if date_col and all_numeric_cols:
            try:
                for numeric_col in all_numeric_cols[:2]:  # Limit to 2 numeric columns
                    plt.figure(figsize=(12, 6))
                    df_temp = df.copy()
                    df_temp[date_col] = pd.to_datetime(df_temp[date_col], errors='coerce')
                    
                    # Drop NaN dates
                    df_temp = df_temp.dropna(subset=[date_col])
                    
                    if len(df_temp) > 30:  # For large datasets, aggregate
                        df_temp.set_index(date_col, inplace=True)
                        df_grouped = df_temp[numeric_col].resample('W').mean()
                        df_grouped = df_grouped.reset_index()
                        x_data = df_grouped[date_col]
                        y_data = df_grouped[numeric_col]
                        title = f'Weekly {numeric_col.replace("_", " ").title()} Trend'
                    else:
                        df_grouped = df_temp.groupby(date_col)[numeric_col].mean().reset_index()
                        x_data = df_grouped[date_col]
                        y_data = df_grouped[numeric_col]
                        title = f'{numeric_col.replace("_", " ").title()} Trend'
                    
                    if len(x_data) > 0 and len(y_data) > 0:
                        plt.plot(x_data, y_data, marker='o', linewidth=2, color='#2E86AB', markersize=6)
                        plt.fill_between(x_data, y_data.min(), y_data, alpha=0.2, color='#2E86AB')
                        plt.title(title, fontsize=16, fontweight='bold', pad=20)
                        plt.xlabel(date_col.replace('_', ' ').title(), fontsize=12)
                        plt.ylabel(numeric_col.replace('_', ' ').title(), fontsize=12)
                        plt.xticks(rotation=45)
                        plt.grid(True, alpha=0.3)
                        plt.tight_layout()
                        
                        chart_file = f'{self.chart_dir}/trend_{numeric_col}.png'
                        plt.savefig(chart_file, dpi=300, bbox_inches='tight')
                        plt.close()
                        chart_files.append(chart_file)
                        print(f"✓ Created trend chart: {chart_file}")
            except Exception as e:
                print(f"⚠ Could not create trend charts: {str(e)}")
                plt.close()
        
        # 2. Category Distribution Charts
        if category_col and all_numeric_cols:
            try:
                for numeric_col in all_numeric_cols[:2]:  # Limit to 2
                    plt.figure(figsize=(12, 6))
                    
                    # Check if numeric column exists
                    if numeric_col not in df.columns:
                        continue
                    
                    # Group by category
                    category_summary = df.groupby(category_col)[numeric_col].agg(['sum', 'mean', 'count']).sort_values('sum', ascending=False)
                    
                    # Limit to top 10 categories if too many
                    if len(category_summary) > 10:
                        category_summary = category_summary.head(10)
                    
                    if len(category_summary) > 0:
                        x_pos = np.arange(len(category_summary))
                        colors = plt.cm.Set3(np.linspace(0, 1, len(category_summary)))
                        
                        plt.bar(x_pos, category_summary['sum'], color=colors, edgecolor='black', linewidth=1)
                        plt.title(f'Total {numeric_col.replace("_", " ").title()} by {category_col.replace("_", " ").title()}', 
                                 fontsize=16, fontweight='bold', pad=20)
                        plt.xlabel(category_col.replace('_', ' ').title(), fontsize=12)
                        plt.ylabel(f'Total {numeric_col.replace("_", " ").title()}', fontsize=12)
                        plt.xticks(x_pos, category_summary.index, rotation=45, ha='right')
                        
                        # Add value labels on bars
                        for i, v in enumerate(category_summary['sum']):
                            plt.text(i, v, f'{v:,.0f}', ha='center', va='bottom', fontsize=9)
                        
                        plt.tight_layout()
                        chart_file = f'{self.chart_dir}/category_{numeric_col}.png'
                        plt.savefig(chart_file, dpi=300, bbox_inches='tight')
                        plt.close()
                        chart_files.append(chart_file)
                        print(f"✓ Created category chart: {chart_file}")
            except Exception as e:
                print(f"⚠ Could not create category charts: {str(e)}")
                plt.close()
        
        # 3. Distribution Histograms for numeric columns
        for numeric_col in all_numeric_cols[:3]:  # Limit to 3
            try:
                if numeric_col in df.columns and pd.api.types.is_numeric_dtype(df[numeric_col]):
                    plt.figure(figsize=(10, 6))
                    plt.hist(df[numeric_col].dropna(), bins=20, color='#2E86AB', edgecolor='black', alpha=0.7)
                    plt.title(f'Distribution of {numeric_col.replace("_", " ").title()}', 
                             fontsize=16, fontweight='bold', pad=20)
                    plt.xlabel(numeric_col.replace('_', ' ').title(), fontsize=12)
                    plt.ylabel('Frequency', fontsize=12)
                    plt.grid(True, alpha=0.3)
                    plt.tight_layout()
                    
                    chart_file = f'{self.chart_dir}/hist_{numeric_col}.png'
                    plt.savefig(chart_file, dpi=300, bbox_inches='tight')
                    plt.close()
                    chart_files.append(chart_file)
                    print(f"✓ Created histogram: {chart_file}")
            except Exception as e:
                print(f"⚠ Could not create histogram for {numeric_col}: {str(e)}")
                plt.close()
        
        # 4. Correlation Heatmap (if multiple numeric columns)
        if len(all_numeric_cols) >= 2:
            try:
                # Filter only existing numeric columns
                valid_numeric_cols = [col for col in all_numeric_cols if col in df.columns]
                if len(valid_numeric_cols) >= 2:
                    plt.figure(figsize=(10, 8))
                    correlation_matrix = df[valid_numeric_cols].corr()
                    sns.heatmap(correlation_matrix, annot=True, cmap='coolwarm', center=0, 
                               square=True, linewidths=1, cbar_kws={"shrink": 0.8})
                    plt.title('Correlation Matrix', fontsize=16, fontweight='bold', pad=20)
                    plt.tight_layout()
                    
                    chart_file = f'{self.chart_dir}/correlation_matrix.png'
                    plt.savefig(chart_file, dpi=300, bbox_inches='tight')
                    plt.close()
                    chart_files.append(chart_file)
                    print(f"✓ Created correlation matrix: {chart_file}")
            except Exception as e:
                print(f"⚠ Could not create correlation matrix: {str(e)}")
                plt.close()
        
        print(f"✓ Generated {len(chart_files)} charts")
        return chart_files
    
    def create_pdf_report(self, df, chart_files, col_mapping):
        """Create comprehensive PDF report with adaptive content"""
        timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
        base_name = os.path.splitext(os.path.basename(self.data_file))[0]
        pdf_filename = f'{self.output_dir}/{base_name}_Report_{timestamp}.pdf'
        
        # Create PDF with Unicode support
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        
        # Add a Unicode font (using standard fonts that support basic characters)
        # Helvetica, Arial, Times, Courier are standard FPDF fonts
        pdf.add_page()
        
        # Title Page
        pdf.set_font('Arial', 'B', 24)
        pdf.set_text_color(46, 134, 171)
        pdf.cell(0, 40, f'{base_name.replace("_", " ").title()} Report', ln=True, align='C')
        
        pdf.set_font('Arial', 'I', 14)
        pdf.set_text_color(100, 100, 100)
        pdf.cell(0, 15, f'Generated on: {datetime.now().strftime("%B %d, %Y at %H:%M:%S")}', 
                ln=True, align='C')
        
        pdf.ln(40)
        pdf.set_font('Arial', '', 12)
        pdf.set_text_color(0, 0, 0)
        pdf.multi_cell(0, 8, 
                      f"This report contains analysis of {len(df):,} records from '{base_name}.csv'. "
                      f"The system automatically detected key columns for analysis.")
        
        # Table of Contents
        pdf.add_page()
        pdf.set_font('Arial', 'B', 18)
        pdf.set_text_color(46, 134, 171)
        pdf.cell(0, 15, 'Table of Contents', ln=True)
        pdf.ln(10)
        
        toc_items = [
            ("Executive Summary", 1),
            ("Data Overview", 2),
            ("Key Metrics", 3),
            ("Visual Analysis", 4),
            ("Detailed Data", 5),
            ("Recommendations", 6)
        ]
        
        pdf.set_font('Arial', '', 12)
        pdf.set_text_color(0, 0, 0)
        for item, page in toc_items:
            pdf.cell(0, 10, f"{item} ................................................. {page}", ln=True)
        
        # Executive Summary
        pdf.add_page()
        pdf.set_font('Arial', 'B', 18)
        pdf.set_text_color(46, 134, 171)
        pdf.cell(0, 15, '1. Executive Summary', ln=True)
        pdf.ln(10)
        
        pdf.set_font('Arial', '', 11)
        
        # Calculate comprehensive metrics
        metrics = []
        metrics.append(f"Total Records Analyzed: {len(df):,}")
        
        date_col = col_mapping.get('date')
        if date_col and date_col in df.columns:
            try:
                # Convert to datetime safely
                df_temp = df.copy()
                df_temp[date_col] = pd.to_datetime(df_temp[date_col], errors='coerce')
                df_temp = df_temp.dropna(subset=[date_col])
                
                if len(df_temp) > 0:
                    min_date = df_temp[date_col].min()
                    max_date = df_temp[date_col].max()
                    date_range = f"{min_date.strftime('%Y-%m-%d')} to {max_date.strftime('%Y-%m-%d')}"
                    duration = (max_date - min_date).days + 1
                    metrics.append(f"Date Range: {date_range}")
                    metrics.append(f"Duration: {duration} days")
            except:
                pass
        
        category_col = col_mapping.get('category')
        if category_col and category_col in df.columns:
            unique_categories = df[category_col].nunique()
            metrics.append(f"Unique Categories: {unique_categories:,}")
            if unique_categories <= 10:
                top_categories = df[category_col].value_counts().head(3).index.tolist()
                metrics.append(f"Top Categories: {', '.join(map(str, top_categories))}")
        
        # Add metrics for all numeric columns
        numeric_cols = [col for col in [col_mapping.get('sales'), col_mapping.get('revenue')] 
                       if col and col in df.columns]
        numeric_cols.extend(col_mapping.get('additional_numeric', []))
        
        for col in numeric_cols:
            if col in df.columns and pd.api.types.is_numeric_dtype(df[col]):
                # Skip if all values are NaN
                if df[col].notna().sum() > 0:
                    metrics.append(f"--- {col.replace('_', ' ').title()} ---")
                    metrics.append(f"  Total: {df[col].sum():,.2f}")
                    metrics.append(f"  Average: {df[col].mean():,.2f}")
                    metrics.append(f"  Median: {df[col].median():,.2f}")
                    metrics.append(f"  Range: {df[col].min():,.2f} to {df[col].max():,.2f}")
        
        for metric in metrics:
            if metric.startswith('---'):
                pdf.set_font('Arial', 'B', 11)
                pdf.cell(0, 6, metric[4:], ln=True)
                pdf.set_font('Arial', '', 11)
            else:
                # Use hyphen instead of bullet for compatibility
                pdf.cell(0, 6, f"- {metric}", ln=True)
        
        # Data Overview
        pdf.add_page()
        pdf.set_font('Arial', 'B', 18)
        pdf.set_text_color(46, 134, 171)
        pdf.cell(0, 15, '2. Data Overview', ln=True)
        pdf.ln(10)
        
        pdf.set_font('Arial', '', 11)
        
        # Column information table
        pdf.set_font('Arial', 'B', 10)
        pdf.cell(60, 10, 'Column Name', border=1, fill=True)
        pdf.cell(40, 10, 'Data Type', border=1, fill=True)
        pdf.cell(40, 10, 'Non-Null Count', border=1, fill=True)
        pdf.cell(40, 10, 'Unique Values', border=1, fill=True, ln=True)
        
        pdf.set_font('Arial', '', 9)
        for col in df.columns:
            pdf.cell(60, 8, col[:25], border=1)
            pdf.cell(40, 8, str(df[col].dtype), border=1)
            pdf.cell(40, 8, str(df[col].count()), border=1)
            pdf.cell(40, 8, str(df[col].nunique()), border=1, ln=True)
        
        # Add charts
        if chart_files:
            pdf.add_page()
            pdf.set_font('Arial', 'B', 18)
            pdf.set_text_color(46, 134, 171)
            pdf.cell(0, 15, '3. Visual Analysis', ln=True)
            pdf.ln(10)
            
            for i, chart in enumerate(chart_files):
                if i % 2 == 0 and i > 0:
                    pdf.add_page()
                
                pdf.set_font('Arial', 'B', 12)
                chart_name = os.path.basename(chart).replace('_', ' ').replace('.png', '')
                pdf.cell(0, 10, f"Chart {i+1}: {chart_name.title()}", ln=True)
                
                # Add image if it exists
                if os.path.exists(chart):
                    try:
                        pdf.image(chart, x=10, y=pdf.get_y() + 5, w=190)
                        pdf.ln(100)
                    except:
                        pdf.cell(0, 10, f"Could not load chart: {chart}", ln=True)
                else:
                    pdf.cell(0, 10, f"Chart file not found: {chart}", ln=True)
        
        # Detailed Data
        pdf.add_page()
        pdf.set_font('Arial', 'B', 18)
        pdf.set_text_color(46, 134, 171)
        pdf.cell(0, 15, '4. Detailed Data', ln=True)
        pdf.ln(10)
        
        # Show sample data (first and last 5 rows)
        pdf.set_font('Arial', 'B', 12)
        pdf.cell(0, 10, 'First 5 Records:', ln=True)
        pdf.ln(5)
        
        # Table header
        pdf.set_font('Arial', 'B', 8)
        display_cols = min(5, len(df.columns))
        col_width = 190 / display_cols
        for col in df.columns[:display_cols]:
            pdf.cell(col_width, 6, str(col)[:15], border=1, fill=True, align='C')
        pdf.ln()
        
        # First 5 rows
        pdf.set_font('Arial', '', 7)
        for _, row in df.head().iterrows():
            for col in df.columns[:display_cols]:
                value = str(row[col])[:15]
                pdf.cell(col_width, 6, value, border=1, align='C')
            pdf.ln()
        
        pdf.ln(10)
        pdf.set_font('Arial', 'B', 12)
        pdf.cell(0, 10, 'Last 5 Records:', ln=True)
        pdf.ln(5)
        
        # Last 5 rows
        pdf.set_font('Arial', 'B', 8)
        for col in df.columns[:display_cols]:
            pdf.cell(col_width, 6, str(col)[:15], border=1, fill=True, align='C')
        pdf.ln()
        
        pdf.set_font('Arial', '', 7)
        for _, row in df.tail().iterrows():
            for col in df.columns[:display_cols]:
                value = str(row[col])[:15]
                pdf.cell(col_width, 6, value, border=1, align='C')
            pdf.ln()
        
        # Recommendations Page
        pdf.add_page()
        pdf.set_font('Arial', 'B', 18)
        pdf.set_text_color(46, 134, 171)
        pdf.cell(0, 15, '5. Insights & Recommendations', ln=True)
        pdf.ln(10)
        
        pdf.set_font('Arial', '', 11)
        
        insights = []
        
        # Generate insights based on data
        if date_col and date_col in df.columns:
            try:
                df_temp = df.copy()
                df_temp[date_col] = pd.to_datetime(df_temp[date_col], errors='coerce')
                df_temp = df_temp.dropna(subset=[date_col])
                
                if len(df_temp) >= 10:
                    recent_data = df_temp.sort_values(date_col).tail(30)
                    sales_col = col_mapping.get('sales')
                    if sales_col and sales_col in df.columns:
                        if df[sales_col].mean() > 0:
                            growth = ((recent_data[sales_col].mean() / df[sales_col].mean()) - 1) * 100
                            if growth > 0:
                                insights.append(f"Positive trend detected: Recent {sales_col.replace('_', ' ')} shows {growth:.1f}% growth compared to overall average")
            except:
                pass
        
        if category_col and category_col in df.columns:
            if df[category_col].nunique() > 10:
                insights.append(f"Consider consolidating {category_col.replace('_', ' ')} categories for better analysis (currently {df[category_col].nunique()} unique values)")
        
        # Check for missing data
        missing_cols = df.columns[df.isnull().any()].tolist()
        if missing_cols:
            insights.append(f"Missing data found in: {', '.join(missing_cols)}. Consider data imputation.")
        
        if not insights:
            insights.append("Data appears clean and well-structured for analysis.")
            insights.append("Consider adding time-series forecasting for predictive insights.")
            insights.append("Explore segmenting data by additional dimensions for deeper insights.")
        
        for insight in insights:
            # Use hyphen instead of bullet
            pdf.cell(0, 8, f"- {insight}", ln=True)
        
        # Footer on last page
        pdf.ln(20)
        pdf.set_font('Arial', 'I', 9)
        pdf.set_text_color(128, 128, 128)
        pdf.cell(0, 10, 'Report generated by Adaptive Analytics System', align='C')
        
        pdf.output(pdf_filename)
        print(f"\n✓ PDF report created: {pdf_filename}")
        print(f"✓ Total pages: {pdf.page_no()}")
        return pdf_filename
    
    def send_email(self, pdf_file, recipient_email, sender_email, sender_password, 
                  smtp_server='smtp.gmail.com', smtp_port=587):
        """Enhanced email function with more customization options"""
        try:
            msg = MIMEMultipart()
            msg['From'] = sender_email
            msg['To'] = recipient_email
            
            base_name = os.path.basename(pdf_file).replace('_', ' ').replace('.pdf', '')
            msg['Subject'] = f'Analytics Report: {base_name}'
            
            # HTML email body
            html_body = f"""
            <html>
                <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                    <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                        <div style="background-color: #2E86AB; padding: 20px; border-radius: 5px; color: white; text-align: center;">
                            <h1>Analytics Report</h1>
                        </div>
                        <div style="padding: 20px; background-color: #f9f9f9; border-radius: 0 0 5px 5px;">
                            <p>Hello,</p>
                            <p>Your automated analytics report is ready for download.</p>
                            
                            <div style="background-color: white; padding: 15px; border-left: 4px solid #2E86AB; margin: 20px 0;">
                                <h3 style="margin-top: 0;">Report Details:</h3>
                                <ul>
                                    <li><strong>Report Name:</strong> {base_name}</li>
                                    <li><strong>Generated:</strong> {datetime.now().strftime("%B %d, %Y at %H:%M")}</li>
                                    <li><strong>File Size:</strong> {os.path.getsize(pdf_file) / 1024:.1f} KB</li>
                                </ul>
                            </div>
                            
                            <p>This report contains comprehensive analysis including:</p>
                            <ul>
                                <li>Executive summary</li>
                                <li>Key metrics and trends</li>
                                <li>Visual charts and graphs</li>
                                <li>Detailed data tables</li>
                                <li>Actionable insights</li>
                            </ul>
                            
                            <p>Please find the report attached to this email.</p>
                            
                            <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #ddd; font-size: 12px; color: #777;">
                                <p>This is an automated email. Please do not reply.</p>
                                <p>Best regards,<br>Automated Analytics System</p>
                            </div>
                        </div>
                    </div>
                </body>
            </html>
            """
            
            msg.attach(MIMEText(html_body, 'html'))
            
            # Attach PDF
            with open(pdf_file, 'rb') as attachment:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(attachment.read())
                encoders.encode_base64(part)
                part.add_header('Content-Disposition', 
                               f'attachment; filename="{os.path.basename(pdf_file)}"')
                msg.attach(part)
            
            # Send email with error handling
            server = smtplib.SMTP(smtp_server, smtp_port)
            server.ehlo()
            server.starttls()
            server.login(sender_email, sender_password)
            server.send_message(msg)
            server.quit()
            
            print(f"✓ Email sent successfully to {recipient_email}")
            return True
            
        except Exception as e:
            print(f"✗ Failed to send email: {str(e)}")
            print("\nTroubleshooting tips:")
            print("1. For Gmail, enable 'App Passwords' in your Google Account")
            print("2. Check if SMTP settings are correct")
            print("3. Verify email credentials")
            return False
    
    def generate_report(self, send_email=False, email_config=None):
        """Enhanced main function with better progress tracking"""
        print("\n" + "="*80)
        print("ADAPTIVE REPORT GENERATOR")
        print("="*80)
        
        start_time = datetime.now()
        
        # Load data
        print("\nSTEP 1: Loading data...")
        df = self.load_data()
        
        # Detect column mapping
        print("\nSTEP 2: Analyzing data structure...")
        col_mapping = self.detect_column_mapping(df)
        
        # Generate charts
        print("\nSTEP 3: Creating visualizations...")
        chart_files = self.generate_charts(df, col_mapping)
        
        # Create PDF
        print("\nSTEP 4: Compiling PDF report...")
        pdf_file = self.create_pdf_report(df, chart_files, col_mapping)
        
        # Calculate execution time
        execution_time = (datetime.now() - start_time).total_seconds()
        
        print("\n" + "="*80)
        print("REPORT GENERATION COMPLETE!")
        print("="*80)
        print(f"Report file: {pdf_file}")
        print(f"Execution time: {execution_time:.2f} seconds")
        print(f"Records processed: {len(df):,}")
        print(f"Charts generated: {len(chart_files)}")
        print("="*80)
        
        # Send email if configured
        if send_email and email_config:
            print("\nSTEP 5: Sending email...")
            self.send_email(pdf_file, **email_config)
        
        return pdf_file


def main():
    """Main function with enhanced user interface"""
    print("""
    ============================================================================
                    ADAPTIVE CSV TO PDF REPORT GENERATOR
    ============================================================================
    """)
    
    # List CSV files
    print("\nAVAILABLE DATA FILES")
    print("-" * 60)
    
    csv_files = [f for f in os.listdir('.') if f.lower().endswith('.csv')]
    if csv_files:
        print("Found the following CSV files:")
        for i, file in enumerate(csv_files, 1):
            file_size = os.path.getsize(file) / 1024
            print(f"  [{i}] {file:<30} ({file_size:.1f} KB)")
        print()
    else:
        print("No CSV files found in current directory.")
        print("A sample data file will be created automatically.\n")
    
    # Get user input
    if csv_files:
        choice = input(f"Select file (1-{len(csv_files)}) or enter custom filename: ").strip()
        try:
            if choice.isdigit() and 1 <= int(choice) <= len(csv_files):
                data_file = csv_files[int(choice) - 1]
            else:
                data_file = choice if choice else 'sample_data.csv'
        except:
            data_file = choice if choice else 'sample_data.csv'
    else:
        data_file = input("Enter CSV filename (or press Enter for sample data): ").strip()
        if not data_file:
            data_file = 'sample_data.csv'
    
    # Add .csv extension if missing
    if not data_file.lower().endswith('.csv'):
        data_file += '.csv'
    
    print(f"\nSelected file: {data_file}")
    
    # Create generator instance
    generator = ReportGenerator(data_file)
    
    # Ask about email
    send_email = False
    email_config = None
    
    email_choice = input("\nSend report via email? (y/n): ").strip().lower()
    if email_choice == 'y':
        print("\nEmail Configuration")
        print("-" * 40)
        print("Note: For Gmail, use App Password (not your regular password)")
        print("      Enable in: Google Account -> Security -> App Passwords\n")
        
        sender_email = input("Your email (sender): ").strip()
        sender_password = input("App password: ").strip()
        recipient_email = input("Recipient email: ").strip()
        
        if all([sender_email, sender_password, recipient_email]):
            send_email = True
            email_config = {
                'recipient_email': recipient_email,
                'sender_email': sender_email,
                'sender_password': sender_password
            }
            print("✓ Email configured")
        else:
            print("Email configuration incomplete. Skipping email.")
    
    # Generate report
    print("\n" + "="*60)
    print("Starting report generation...")
    print("="*60)
    
    try:
        pdf_file = generator.generate_report(
            send_email=send_email,
            email_config=email_config
        )
        
        print(f"\nReport successfully generated!")
        print(f"Location: {os.path.abspath(pdf_file)}")
        
        # Offer to open the file
        open_choice = input("\nOpen the PDF file? (y/n): ").strip().lower()
        if open_choice == 'y':
            try:
                if os.name == 'nt':  # Windows
                    os.startfile(pdf_file)
                elif os.name == 'posix':  # macOS, Linux
                    os.system(f'open "{pdf_file}"' if sys.platform == 'darwin' else f'xdg-open "{pdf_file}"')
                print("Opening PDF...")
            except:
                print("Could not open PDF automatically. Please open manually.")
        
    except Exception as e:
        print(f"\nError generating report: {str(e)}")
        import traceback
        traceback.print_exc()
        print("Please check your data file format and try again.")
    
    print("\n" + "="*60)
    print("Thank you for using the Adaptive Report Generator!")
    print("="*60)


if __name__ == "__main__":
    main()