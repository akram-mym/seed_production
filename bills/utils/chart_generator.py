# bills/utils/chart_generator.py
"""
Chart Generator Module for SBC Bill Analysis
Generates various types of charts with optimized performance and interactive features
"""

import matplotlib
matplotlib.use('Agg')  # Non-GUI backend for Django

import matplotlib.pyplot as plt
import io
import base64
import seaborn as sns
import numpy as np
import warnings
from datetime import datetime
from typing import List, Dict, Optional, Tuple, Any

warnings.filterwarnings('ignore')

# Color scheme constants
COLORS = {
    'debit': '#ff6b6b',
    'credit': '#51cf66',
    'net': '#3498db',
    'growth': '#e74c3c',
    'background': '#f8f9fa',
    'text': '#2c3e50',
    'grid': '#e1e5eb',
}

class ChartGenerator:
    """
    Generate various types of charts for bill analysis with optimized performance
    """
    
    def __init__(self, dpi: int = 100, figsize: tuple = (12, 6)):
        """
        Initialize chart generator with default settings
        
        Args:
            dpi: Resolution for generated charts
            figsize: Default figure size (width, height)
        """
        self.dpi = dpi
        self.figsize = figsize
        
        # Configure matplotlib styles
        self._configure_styles()
        
        # Chart cache for performance
        self._cache = {}
    
    def _configure_styles(self) -> None:
        """Configure matplotlib and seaborn styles"""
        try:
            plt.style.use('seaborn-v0_8-darkgrid')
        except:
            plt.style.use('default')
        
        sns.set_palette("husl")
        
        # Font configurations
        plt.rcParams.update({
            'font.size': 10,
            'axes.labelsize': 12,
            'axes.titlesize': 14,
            'legend.fontsize': 10,
            'figure.dpi': self.dpi,
            'savefig.dpi': self.dpi,
            'figure.figsize': self.figsize,
        })
    
    def _create_figure(self, figsize: Optional[tuple] = None) -> Tuple[plt.Figure, plt.Axes]:
        """
        Create a new figure with consistent styling
        
        Args:
            figsize: Optional custom figure size
        
        Returns:
            Tuple of (figure, axes)
        """
        size = figsize or self.figsize
        fig, ax = plt.subplots(figsize=size)
        ax.grid(True, alpha=0.3, linestyle='--')
        return fig, ax
    
    def _add_value_labels(self, ax: plt.Axes, values: List[float], 
                         positions: List, color: str = '#2c3e50',
                         offset: int = 5, fontsize: int = 8) -> None:
        """
        Add value labels on chart elements
        
        Args:
            ax: Matplotlib axes
            values: List of values to label
            positions: List of positions (x coordinates)
            color: Label color
            offset: Offset from data point
            fontsize: Font size
        """
        for pos, val in zip(positions, values):
            if val > 0:
                ax.annotate(
                    f'{val:,.0f}',
                    xy=(pos, val),
                    xytext=(0, offset),
                    textcoords='offset points',
                    ha='center',
                    va='bottom' if offset > 0 else 'top',
                    fontsize=fontsize,
                    color=color,
                    fontweight='bold'
                )
    
    def create_monthly_chart(self, monthly_data: List[Dict], 
                            chart_type: str = 'line', 
                            total_credit: float = 0) -> Optional[str]:
        """
        Generate monthly bill chart with interactive tooltips
        
        Args:
            monthly_data: List of monthly data dictionaries
            chart_type: 'line', 'bar', or 'stack'
            total_credit: Total credit amount for footer
        
        Returns:
            base64 encoded image string or None
        """
        if not monthly_data:
            return None
        
        cache_key = f"monthly_{chart_type}_{total_credit}"
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        try:
            fig, ax = self._create_figure((14, 7))
            
            months = [d['month'][:3] for d in monthly_data]
            debts = [float(d['debt']) for d in monthly_data]
            credits = [float(d['credit']) for d in monthly_data]
            net = [float(d.get('net', 0)) for d in monthly_data]
            
            x_positions = np.arange(len(months))
            
            # Generate chart based on type
            if chart_type == 'line':
                self._create_line_chart(ax, months, debts, credits, net, x_positions)
            elif chart_type == 'bar':
                self._create_bar_chart(ax, months, debts, credits, net, x_positions)
            elif chart_type == 'stack':
                self._create_stacked_chart(ax, months, debts, credits, x_positions)
            
            # Configure axes and labels
            ax.set_xlabel('Month', fontsize=12, fontweight='bold')
            ax.set_ylabel('Amount (Taka)', fontsize=12, fontweight='bold')
            ax.set_title('Monthly Bill Analysis', fontsize=16, fontweight='bold', pad=20)
            ax.legend(loc='best', fontsize=10, framealpha=0.9)
            ax.set_xticks(x_positions)
            ax.set_xticklabels(months, rotation=45, ha='right')
            
            plt.tight_layout()
            
            # Add footer with total credit
            total_debt = sum(debts)
            net_balance = total_debt + total_credit
            self._add_footer(ax, total_credit, total_debt, net_balance)
            
            result = self._save_chart()
            self._cache[cache_key] = result
            return result
            
        except Exception as e:
            print(f"Monthly chart error: {e}")
            return None
        finally:
            plt.close('all')
    
    def _create_line_chart(self, ax: plt.Axes, months: List[str], 
                          debts: List[float], credits: List[float],
                          net: List[float], x_positions: np.ndarray) -> None:
        """Create line chart with markers and labels"""
        ax.plot(months, debts, marker='o', label='Debit', 
               linewidth=2.5, markersize=8, color=COLORS['debit'],
               markerfacecolor=COLORS['debit'], markeredgecolor='white',
               markeredgewidth=1)
        ax.plot(months, credits, marker='s', label='Credit', 
               linewidth=2.5, markersize=8, color=COLORS['credit'],
               markerfacecolor=COLORS['credit'], markeredgecolor='white',
               markeredgewidth=1)
        ax.plot(months, net, marker='^', label='Net', 
               linewidth=2.5, markersize=8, linestyle='--', 
               color=COLORS['net'], markerfacecolor=COLORS['net'],
               markeredgecolor='white', markeredgewidth=1)
        
        # Add value labels
        for i, (debt, credit) in enumerate(zip(debts, credits)):
            if debt > 0:
                ax.annotate(f'{debt:,.0f}', xy=(i, debt), xytext=(0, 10),
                           textcoords='offset points', ha='center', va='bottom',
                           fontsize=8, color=COLORS['debit'], fontweight='bold')
            if credit > 0:
                ax.annotate(f'{credit:,.0f}', xy=(i, credit), xytext=(0, -15),
                           textcoords='offset points', ha='center', va='top',
                           fontsize=8, color=COLORS['credit'], fontweight='bold')
    
    def _create_bar_chart(self, ax: plt.Axes, months: List[str],
                         debts: List[float], credits: List[float],
                         net: List[float], x_positions: np.ndarray) -> None:
        """Create grouped bar chart"""
        width = 0.25
        bars1 = ax.bar(x_positions - width, debts, width, label='Debit',
                      alpha=0.8, color=COLORS['debit'], edgecolor='white')
        bars2 = ax.bar(x_positions, credits, width, label='Credit',
                      alpha=0.8, color=COLORS['credit'], edgecolor='white')
        bars3 = ax.bar(x_positions + width, net, width, label='Net',
                      alpha=0.8, color=COLORS['net'], edgecolor='white')
        
        # Add value labels
        for bar in bars1:
            if bar.get_height() > 0:
                ax.annotate(f'{bar.get_height():,.0f}',
                           xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                           xytext=(0, 3), textcoords="offset points",
                           ha='center', va='bottom', fontsize=7, color=COLORS['debit'])
        for bar in bars2:
            if bar.get_height() > 0:
                ax.annotate(f'{bar.get_height():,.0f}',
                           xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                           xytext=(0, 3), textcoords="offset points",
                           ha='center', va='bottom', fontsize=7, color=COLORS['credit'])
    
    def _create_stacked_chart(self, ax: plt.Axes, months: List[str],
                             debts: List[float], credits: List[float],
                             x_positions: np.ndarray) -> None:
        """Create stacked bar chart"""
        ax.bar(months, debts, label='Debit', alpha=0.8, color=COLORS['debit'])
        ax.bar(months, credits, bottom=debts, label='Credit',
               alpha=0.8, color=COLORS['credit'])
        
        # Add value labels
        for i, (debt, credit) in enumerate(zip(debts, credits)):
            total = debt + credit
            if total > 0:
                ax.annotate(f'{total:,.0f}', xy=(i, total), xytext=(0, 5),
                           textcoords="offset points", ha='center', va='bottom',
                           fontsize=8, fontweight='bold', color=COLORS['text'])
    
    def _add_footer(self, ax: plt.Axes, total_credit: float, 
                   total_debt: float, net_balance: float) -> None:
        """Add footer text with summary information"""
        footer_text = (f'Total Credit: {total_credit:,.2f} Taka | '
                      f'Total Debit: {total_debt:,.2f} Taka | '
                      f'Net Balance: {net_balance:,.2f} Taka')
        plt.figtext(0.5, 0.01, footer_text, ha='center', fontsize=10,
                   style='italic', bbox=dict(boxstyle='round,pad=0.5',
                   facecolor=COLORS['background'], alpha=0.8))
    
    def create_landlord_chart(self, landlord_data: List[Dict], 
                             limit: int = 10) -> Optional[str]:
        """
        Generate landlord-wise bill chart
        
        Args:
            landlord_data: List of landlord analysis data
            limit: Number of top landlords to display
        
        Returns:
            base64 encoded image string or None
        """
        if not landlord_data:
            return None
        
        try:
            fig, ax = self._create_figure((12, 8))
            
            # Prepare data
            names = []
            debts = []
            credits = []
            
            for d in landlord_data[:limit]:
                name = d.get('cc_ID__FName', '')
                lname = d.get('cc_ID__LName', '')
                full_name = f"{name} {lname}".strip()
                names.append(full_name[:15] + '...' if len(full_name) > 15 else full_name or 'Unknown')
                debts.append(float(d.get('total_debt', 0) or 0))
                credits.append(float(d.get('total_credit', 0) or 0))
            
            x_positions = np.arange(len(names))
            width = 0.35
            
            ax.bar(x_positions - width/2, debts, width, label='Debit',
                  alpha=0.7, color=COLORS['debit'])
            ax.bar(x_positions + width/2, credits, width, label='Credit',
                  alpha=0.7, color=COLORS['credit'])
            
            # Add value labels
            for i, (debt, credit) in enumerate(zip(debts, credits)):
                if debt > 0:
                    ax.annotate(f'{debt:,.0f}', xy=(i - width/2, debt),
                               xytext=(0, 3), textcoords="offset points",
                               ha='center', va='bottom', fontsize=8, color=COLORS['debit'])
                if credit > 0:
                    ax.annotate(f'{credit:,.0f}', xy=(i + width/2, credit),
                               xytext=(0, 3), textcoords="offset points",
                               ha='center', va='bottom', fontsize=8, color=COLORS['credit'])
            
            ax.set_xlabel('Landlord', fontsize=12, fontweight='bold')
            ax.set_ylabel('Amount (Taka)', fontsize=12, fontweight='bold')
            ax.set_title(f'Top {limit} Landlords - Bill Analysis', 
                        fontsize=16, fontweight='bold')
            ax.set_xticks(x_positions)
            ax.set_xticklabels(names, rotation=45, ha='right')
            ax.legend(loc='best')
            
            plt.tight_layout()
            return self._save_chart()
            
        except Exception as e:
            print(f"Landlord chart error: {e}")
            return None
        finally:
            plt.close('all')
    
    def create_pie_chart(self, debt: float, credit: float) -> Optional[str]:
        """
        Generate pie chart showing debit vs credit ratio
        
        Args:
            debt: Total debit amount
            credit: Total credit amount
        
        Returns:
            base64 encoded image string or None
        """
        try:
            fig, ax = self._create_figure((10, 8))
            
            labels = ['Debit', 'Credit']
            sizes = [float(debt), float(credit)]
            colors = [COLORS['debit'], COLORS['credit']]
            explode = (0.05, 0.05)
            
            if sum(sizes) == 0:
                ax.text(0.5, 0.5, 'No Data Available', 
                       ha='center', va='center', fontsize=16)
                ax.axis('off')
            else:
                # Filter out zero values
                non_zero = [(l, s, c) for l, s, c in zip(labels, sizes, colors) if s > 0]
                if non_zero:
                    labels, sizes, colors = zip(*non_zero)
                    ax.pie(sizes, explode=explode[:len(labels)], labels=labels,
                          colors=colors, autopct='%1.1f%%', shadow=True,
                          startangle=90, textprops={'fontsize': 14})
                    ax.axis('equal')
                else:
                    ax.text(0.5, 0.5, 'No Data Available',
                           ha='center', va='center', fontsize=16)
                    ax.axis('off')
            
            ax.set_title('Debit vs Credit Ratio', fontsize=16, fontweight='bold')
            plt.tight_layout()
            return self._save_chart()
            
        except Exception as e:
            print(f"Pie chart error: {e}")
            return None
        finally:
            plt.close('all')
    
    def create_daily_trend_chart(self, daily_data: List[Dict], 
                                 days: int = 30) -> Optional[str]:
        """
        Generate daily trend chart
        
        Args:
            daily_data: List of daily data dictionaries
            days: Number of days to display
        
        Returns:
            base64 encoded image string or None
        """
        if not daily_data:
            return None
        
        try:
            data = daily_data[:days]
            fig, ax = self._create_figure((15, 6))
            
            dates = [d['date'] for d in data]
            debts = [float(d['debt']) for d in data]
            credits = [float(d['credit']) for d in data]
            
            ax.plot(dates, debts, marker='o', label='Debit', 
                   linewidth=1.5, markersize=4, color=COLORS['debit'])
            ax.plot(dates, credits, marker='s', label='Credit',
                   linewidth=1.5, markersize=4, color=COLORS['credit'])
            
            ax.set_xlabel('Date', fontsize=12, fontweight='bold')
            ax.set_ylabel('Amount (Taka)', fontsize=12, fontweight='bold')
            ax.set_title('Daily Bill Trend', fontsize=16, fontweight='bold')
            ax.legend(loc='best')
            ax.set_xticks(ax.get_xticks()[::max(1, len(dates)//10)])
            ax.set_xticklabels(ax.get_xticklabels(), rotation=45)
            
            plt.tight_layout()
            return self._save_chart()
            
        except Exception as e:
            print(f"Daily trend error: {e}")
            return None
        finally:
            plt.close('all')
    
    def create_yearly_comparison(self, yearly_data: List[Dict]) -> Optional[str]:
        """
        Generate year-over-year comparison chart
        
        Args:
            yearly_data: List of yearly data dictionaries
        
        Returns:
            base64 encoded image string or None
        """
        if not yearly_data:
            return None
        
        try:
            fig, ax1 = plt.subplots(figsize=(12, 6))
            ax1.grid(True, alpha=0.3, linestyle='--')
            
            years = [d['year'] for d in yearly_data]
            totals = [float(d['debt'] + d['credit']) for d in yearly_data]
            growths = [float(d.get('growth', 0) or 0) for d in yearly_data]
            
            # Bar chart - Total amounts
            bars = ax1.bar(years, totals, alpha=0.7, color=COLORS['net'],
                          label='Total Bills')
            ax1.set_xlabel('Year', fontsize=12, fontweight='bold')
            ax1.set_ylabel('Total Amount (Taka)', fontsize=12, color=COLORS['net'])
            ax1.tick_params(axis='y', labelcolor=COLORS['net'])
            
            # Add value labels on bars
            for bar, total in zip(bars, totals):
                ax1.annotate(f'{total:,.0f}',
                            xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                            xytext=(0, 5), textcoords="offset points",
                            ha='center', va='bottom', fontsize=9)
            
            # Line chart - Growth percentage
            ax2 = ax1.twinx()
            ax2.plot(years, growths, marker='o', color=COLORS['growth'],
                    linewidth=2, markersize=8, label='Growth %')
            ax2.set_ylabel('Growth %', fontsize=12, color=COLORS['growth'])
            ax2.tick_params(axis='y', labelcolor=COLORS['growth'])
            
            # Combine legends
            lines1, labels1 = ax1.get_legend_handles_labels()
            lines2, labels2 = ax2.get_legend_handles_labels()
            ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper left')
            
            ax1.set_title('Year-over-Year Bill Analysis', fontsize=16, fontweight='bold')
            plt.tight_layout()
            return self._save_chart()
            
        except Exception as e:
            print(f"Yearly comparison error: {e}")
            return None
        finally:
            plt.close('all')
    
    def _save_chart(self, dpi: Optional[int] = None) -> Optional[str]:
        """
        Save current chart to base64 encoded string
        
        Args:
            dpi: Optional custom DPI
        
        Returns:
            base64 encoded image string or None
        """
        try:
            buffer = io.BytesIO()
            plt.savefig(buffer, format='png', dpi=dpi or self.dpi,
                       bbox_inches='tight', facecolor='white')
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.getvalue()).decode()
            return image_base64
        except Exception as e:
            print(f"Save chart error: {e}")
            return None
        finally:
            plt.close('all')
    
    def clear_cache(self) -> None:
        """Clear the chart cache to free memory"""
        self._cache.clear()
    
    def get_chart_info(self) -> Dict[str, Any]:
        """
        Get information about the chart generator configuration
        
        Returns:
            Dictionary with configuration details
        """
        return {
            'dpi': self.dpi,
            'figsize': self.figsize,
            'cache_size': len(self._cache),
            'styles': {
                'debit_color': COLORS['debit'],
                'credit_color': COLORS['credit'],
                'net_color': COLORS['net'],
            }
        }


# =============================================
# UTILITY FUNCTIONS FOR BATCH PROCESSING
# =============================================

def generate_all_charts(monthly_data: List[Dict],
                       landlord_data: List[Dict],
                       daily_data: List[Dict],
                       yearly_data: List[Dict],
                       total_debt: float,
                       total_credit: float,
                       chart_type: str = 'line') -> Dict[str, Optional[str]]:
    """
    Generate all charts at once for performance
    
    Args:
        monthly_data: Monthly bill data
        landlord_data: Landlord analysis data
        daily_data: Daily trend data
        yearly_data: Yearly comparison data
        total_debt: Total debit amount
        total_credit: Total credit amount
        chart_type: Chart type for monthly chart
    
    Returns:
        Dictionary with all chart base64 strings
    """
    generator = ChartGenerator()
    
    return {
        'monthly_chart': generator.create_monthly_chart(monthly_data, chart_type, total_credit),
        'landlord_chart': generator.create_landlord_chart(landlord_data),
        'pie_chart': generator.create_pie_chart(total_debt, total_credit),
        'daily_chart': generator.create_daily_trend_chart(daily_data),
        'yearly_chart': generator.create_yearly_comparison(yearly_data),
    }