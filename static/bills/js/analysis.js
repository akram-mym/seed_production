// static/bills/js/analysis.js
// SBC Bill Analysis Dashboard - Interactive Features

document.addEventListener('DOMContentLoaded', function() {
    'use strict';

    // ============================================
    // 1. CHART TYPE AUTO-SUBMIT
    // ============================================
    const chartTypeRadios = document.querySelectorAll('input[name="chart_type"]');
    chartTypeRadios.forEach(radio => {
        radio.addEventListener('change', function() {
            this.closest('form').submit();
        });
    });

    // ============================================
    // 2. FILTER RESET
    // ============================================
    const resetBtn = document.querySelector('.btn-secondary');
    if (resetBtn) {
        resetBtn.addEventListener('click', function(e) {
            e.preventDefault();
            window.location.href = window.location.pathname;
        });
    }

    // ============================================
    // 3. BOOTSTRAP TOOLTIPS INITIALIZATION
    // ============================================
    const tooltips = document.querySelectorAll('[data-bs-toggle="tooltip"]');
    if (tooltips.length > 0 && typeof bootstrap !== 'undefined') {
        tooltips.forEach(tooltip => {
            new bootstrap.Tooltip(tooltip);
        });
    }

    // ============================================
    // 4. EXPORT BUTTONS - LOADING EFFECT
    // ============================================
    const exportBtns = document.querySelectorAll('.btn-success, .btn-danger, .btn-primary');
    exportBtns.forEach(btn => {
        // Save original text
        btn.setAttribute('data-original-text', btn.innerHTML);
        
        btn.addEventListener('click', function(e) {
            // Don't show loading for reset buttons
            if (this.classList.contains('btn-secondary')) return;
            
            const originalText = this.getAttribute('data-original-text');
            this.innerHTML = '<i class="fas fa-spinner fa-spin me-1"></i> Generating...';
            this.disabled = true;
            
            // Restore after 3 seconds (or when download completes)
            setTimeout(() => {
                this.innerHTML = originalText;
                this.disabled = false;
            }, 3000);
        });
    });

    // ============================================
    // 5. CHART HOVER EFFECTS
    // ============================================
    const chartImages = document.querySelectorAll('.card-body img');
    chartImages.forEach(img => {
        img.addEventListener('mouseenter', function() {
            this.style.cursor = 'pointer';
            this.style.opacity = '0.92';
            this.style.transition = 'all 0.3s ease';
        });
        img.addEventListener('mouseleave', function() {
            this.style.opacity = '1';
        });
    });

    // ============================================
    // 6. CUSTOM TOOLTIP SYSTEM (Hover Cards)
    // ============================================
    function initCustomTooltips() {
        const tooltipContainers = document.querySelectorAll('.tooltip-container');
        
        tooltipContainers.forEach(container => {
            const tooltipText = container.querySelector('.tooltip-text');
            if (!tooltipText) return;

            // Mouse enter - adjust position if needed
            container.addEventListener('mouseenter', function() {
                const rect = tooltipText.getBoundingClientRect();
                const viewportWidth = window.innerWidth;
                const viewportHeight = window.innerHeight;
                
                // Horizontal adjustment
                if (rect.right > viewportWidth - 20) {
                    tooltipText.style.left = 'auto';
                    tooltipText.style.right = '0';
                    tooltipText.style.transform = 'translateX(0)';
                }
                if (rect.left < 20) {
                    tooltipText.style.left = '0';
                    tooltipText.style.transform = 'translateX(0)';
                }
                
                // Vertical adjustment
                if (rect.top < 50) {
                    tooltipText.style.bottom = 'auto';
                    tooltipText.style.top = '120%';
                    tooltipText.style.transform = 'translateX(-50%)';
                    
                    // Fix arrow direction
                    const arrow = tooltipText.querySelector('::before');
                    if (arrow) {
                        arrow.style.top = '-16px';
                        arrow.style.borderTopColor = 'transparent';
                        arrow.style.borderBottomColor = '#2c3e50';
                    }
                }
            });

            // Mouse leave - reset position
            container.addEventListener('mouseleave', function() {
                tooltipText.style.left = '50%';
                tooltipText.style.right = 'auto';
                tooltipText.style.top = 'auto';
                tooltipText.style.bottom = '130%';
                tooltipText.style.transform = 'translateX(-50%)';
            });
        });
    }

    // ============================================
    // 7. SHOW CREDIT DETAILS ON HOVER
    // ============================================
    function showCreditDetails(element) {
        const creditValue = element.getAttribute('data-credit') || 
                           element.textContent.trim();
        const landlordName = element.getAttribute('data-name') || 'All Landlords';
        const bills = element.getAttribute('data-bills') || 'N/A';
        const debit = element.getAttribute('data-debit') || 'N/A';
        
        const tooltipText = element.parentElement.querySelector('.tooltip-text');
        if (tooltipText) {
            tooltipText.innerHTML = `
                <strong>${landlordName}</strong>
                <hr style="margin: 6px 0; border-color: rgba(255,255,255,0.15);">
                <span class="badge bg-success">💰 Credit: ${creditValue}</span><br>
                <span class="badge bg-danger">📉 Debit: ${debit}</span><br>
                <span class="badge bg-info">📄 Bills: ${bills}</span>
            `;
        }
    }

    // ============================================
    // 8. CHART CLICK - SHOW SUMMARY
    // ============================================
    const charts = document.querySelectorAll('.card-body img');
    charts.forEach(chart => {
        chart.addEventListener('click', function() {
            // Get data from attributes or use default values
            const totalCredit = this.getAttribute('data-total-credit') || 
                               document.querySelector('.credit-highlight')?.textContent?.trim() || '0';
            const totalDebit = this.getAttribute('data-total-debit') || 
                              document.querySelector('.text-danger.fw-bold')?.textContent?.trim() || '0';
            
            // Clean up numbers
            const cleanCredit = parseFloat(totalCredit.replace(/,/g, '')) || 0;
            const cleanDebit = parseFloat(totalDebit.replace(/,/g, '')) || 0;
            const netBalance = cleanDebit + cleanCredit;
            
            // Show interactive modal/summary
            const summaryMessage = `
📊 Bill Analysis Summary
━━━━━━━━━━━━━━━━━━━━━━━━
💰 Total Credit: ${cleanCredit.toFixed(2)} Taka
📉 Total Debit: ${cleanDebit.toFixed(2)} Taka
⚖️ Net Balance: ${netBalance.toFixed(2)} Taka
━━━━━━━━━━━━━━━━━━━━━━━━
💡 Click OK to zoom chart
            `;
            
            if (confirm(summaryMessage)) {
                // Zoom animation
                this.style.transform = 'scale(1.05)';
                this.style.boxShadow = '0 8px 32px rgba(0,0,0,0.2)';
                this.style.transition = 'all 0.3s ease';
                
                setTimeout(() => {
                    this.style.transform = 'scale(1)';
                    this.style.boxShadow = 'none';
                }, 800);
            }
        });
    });

    // ============================================
    // 9. TABLE ROW HOVER EFFECTS
    // ============================================
    const tableRows = document.querySelectorAll('#landlordTable tbody tr');
    tableRows.forEach(row => {
        row.addEventListener('mouseenter', function() {
            this.style.backgroundColor = '#f0f8ff';
            this.style.transition = 'background-color 0.3s ease';
            this.style.cursor = 'pointer';
        });
        row.addEventListener('mouseleave', function() {
            this.style.backgroundColor = '';
        });
        
        // Click to show row details
        row.addEventListener('click', function() {
            const name = this.querySelector('td:nth-child(3)')?.textContent?.trim() || 'Unknown';
            const credit = this.querySelector('td:nth-child(6)')?.textContent?.trim() || '0';
            const debit = this.querySelector('td:nth-child(5)')?.textContent?.trim() || '0';
            const bills = this.querySelector('td:nth-child(7)')?.textContent?.trim() || '0';
            
            alert(`📋 Landlord Details
━━━━━━━━━━━━━━━━━━━━━━━━
👤 Name: ${name}
💰 Credit: ${credit}
📉 Debit: ${debit}
📄 Bills: ${bills}
━━━━━━━━━━━━━━━━━━━━━━━━`);
        });
    });

    // ============================================
    // 10. KEYBOARD SHORTCUTS
    // ============================================
    document.addEventListener('keydown', function(e) {
        // Ctrl + R - Reset filters
        if (e.ctrlKey && e.key === 'r') {
            e.preventDefault();
            window.location.href = window.location.pathname;
        }
        
        // Ctrl + E - Export Excel
        if (e.ctrlKey && e.key === 'e') {
            const excelBtn = document.querySelector('.btn-success');
            if (excelBtn) excelBtn.click();
        }
        
        // Ctrl + P - Print
        if (e.ctrlKey && e.key === 'p') {
            // Let browser handle print
        }
    });

    // ============================================
    // 11. RESPONSIVE TOOLTIP POSITIONING
    // ============================================
    function repositionTooltips() {
        const tooltips = document.querySelectorAll('.tooltip-container .tooltip-text');
        tooltips.forEach(tip => {
            // Reset styles first
            tip.style.left = '';
            tip.style.right = '';
            tip.style.transform = '';
            tip.style.top = '';
            tip.style.bottom = '';
            
            const rect = tip.getBoundingClientRect();
            const viewportWidth = window.innerWidth;
            
            if (viewportWidth < 768) {
                // Mobile: center tooltip
                tip.style.left = '50%';
                tip.style.transform = 'translateX(-50%)';
                tip.style.width = '200px';
            } else if (rect.right > viewportWidth - 20) {
                tip.style.left = 'auto';
                tip.style.right = '0';
                tip.style.transform = 'translateX(0)';
                tip.style.width = '250px';
            }
        });
    }

    // ============================================
    // 12. LOADING STATE FOR FILTERS
    // ============================================
    const filterForm = document.querySelector('.filter-section form');
    if (filterForm) {
        filterForm.addEventListener('submit', function() {
            const submitBtn = this.querySelector('button[type="submit"]');
            if (submitBtn) {
                submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-1"></i> Loading...';
                submitBtn.disabled = true;
            }
        });
    }

    // ============================================
    // INITIALIZATION
    // ============================================
    
    // Initialize custom tooltips
    initCustomTooltips();
    
    // Reposition tooltips on window resize
    let resizeTimer;
    window.addEventListener('resize', function() {
        clearTimeout(resizeTimer);
        resizeTimer = setTimeout(repositionTooltips, 250);
    });
    
    // Initial reposition after a short delay
    setTimeout(repositionTooltips, 500);

    // ============================================
    // CONSOLE LOGGING (Debug info)
    // ============================================
    console.log('✅ SBC Bill Analysis Dashboard loaded successfully');
    console.log('📊 Interactive features enabled:');
    console.log('  - Chart type auto-submit');
    console.log('  - Custom tooltips');
    console.log('  - Chart click summary');
    console.log('  - Table row click details');
    console.log('  - Keyboard shortcuts (Ctrl+R=Reset, Ctrl+E=Export)');
    
    // Get total credit from DOM
    const creditElement = document.querySelector('.credit-highlight');
    if (creditElement) {
        console.log(`💰 Total Credit: ${creditElement.textContent.trim()}`);
    }
    
    const debitElement = document.querySelector('.text-danger.fw-bold');
    if (debitElement) {
        console.log(`📉 Total Debit: ${debitElement.textContent.trim()}`);
    }

    console.log('🚀 Ready for interaction!');
});