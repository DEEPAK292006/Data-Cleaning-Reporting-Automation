/**
 * AutoClean & Report - Client-side Interactive Dashboard & Preprocessing Engine
 */

document.addEventListener('DOMContentLoaded', () => {
    // App State
    let rawDataset = [];
    let cleanedDataset = [];
    let headers = [];
    let auditTrail = [];
    let currentTab = 'cleaned'; // 'cleaned', 'raw', 'diff'
    let currentPage = 1;
    const rowsPerPage = 12;
    
    // Chart instances
    let nullChartInstance = null;
    let categoryChartInstance = null;

    // Preset Dirty Datasets
    const PRESETS = {
        sales: [
            ["Transaction ID", "Date", "Product Name", "Category", "Region", "Quantity", "Unit Price", "Customer Rating"],
            ["TRX-1001", "2023-01-15", " Laptop Pro 15 ", "Electronics", "North", "2", "1200.00", "4.5"],
            ["TRX-1002", "2023/01/16", "laptop pro 15", "electronics", "north", "1", "1200.00", "4.0"],
            ["TRX-1003", "17-Jan-2023", "Wireless Mouse", "Accessories", "South", "5", "25.00", "N/A"],
            ["TRX-1004", "2023.01.18", "Mechanical Keyboard", "Accessories", "West", "-3", "-85.00", "4.8"],
            ["TRX-1004", "2023.01.18", "Mechanical Keyboard", "Accessories", "West", "-3", "-85.00", "4.8"], // Duplicate
            ["TRX-1005", "2023-01-20", "4K Monitor 27in", "ELECTRONICS", "N/A", "1", "350.00", "3.9"],
            ["TRX-1006", "INVALID_DATE", "USB-C Hub Multi", "accessories", "East", "4", "49.99", "5.0"],
            ["TRX-1007", "2023-01-22", "Noise-Cancel Headphones", "Electronics", "North", "null", "299.99", ""],
            ["TRX-1008", "2023-01-23", "  USB-C Hub Multi", "Accessories", "south", "10", "49.99", "4.2"],
            ["TRX-1009", "2023-01-24", "Laptop Pro 15", "Electronics", "West", "1", "1200.00", "4.7"],
            ["TRX-1010", "2023-01-25", "Wireless Mouse", "", "East", "2", "25.00", "4.1"]
        ],
        customers: [
            ["Customer ID", "Signup Date", "Full Name", "Email Address", "Plan Type", "Monthly Spend", "Status"],
            ["CUST-01", "2023-02-01", " alice smith ", "alice@example.com", "Premium", "99.00", "Active"],
            ["CUST-02", "02/05/2023", "ALICE SMITH", "alice@example.com", "premium", "99.00", "Active"], // Dupe profile
            ["CUST-03", "2023.02.10", "bob jones", "bob.jones@domain.org", "Basic", "-15.00", "Active"],
            ["CUST-04", "2023-02-12", "Charlie Brown", "charlie@web.io", "null", "49.00", "Pending"],
            ["CUST-05", "15-Feb-2023", "David Miller", "N/A", "Enterprise", "299.00", "ACTIVE"],
            ["CUST-06", "2023-02-20", "eva green", "eva@company.com", "Basic", "29.00", "n/a"]
        ],
        inventory: [
            ["SKU ID", "Last Restock", "Item Description", "Warehouse Zone", "Stock Level", "Cost Per Unit"],
            ["SKU-881", "2023-03-01", " Ergonomic Chair ", "Zone A", "45", "180.00"],
            ["SKU-882", "2023/03/02", "Ergonomic Chair", "ZONE A", "-10", "180.00"],
            ["SKU-883", "03-03-2023", "Standing Desk 60in", "zone b", "12", "450.00"],
            ["SKU-884", "INVALID", "Monitor Arm Dual", "N/A", "null", "-75.00"],
            ["SKU-884", "INVALID", "Monitor Arm Dual", "N/A", "null", "-75.00"] // Dupe
        ]
    };

    // Initialize DOM Elements
    const dropzone = document.getElementById('dropzone');
    const fileInput = document.getElementById('fileInput');
    const btnLoadSales = document.getElementById('btnLoadSales');
    const btnLoadCustomers = document.getElementById('btnLoadCustomers');
    const btnLoadInventory = document.getElementById('btnLoadInventory');
    const btnExecuteClean = document.getElementById('btnExecuteClean');
    
    const tabCleaned = document.getElementById('tabCleaned');
    const tabRaw = document.getElementById('tabRaw');
    const tabDiff = document.getElementById('tabDiff');
    const searchInput = document.getElementById('searchInput');
    const mainTable = document.getElementById('mainTable');
    const tableHeader = document.getElementById('tableHeader');
    const tableBody = document.getElementById('tableBody');
    const recordCountInfo = document.getElementById('recordCountInfo');
    const btnPrevPage = document.getElementById('btnPrevPage');
    const btnNextPage = document.getElementById('btnNextPage');
    const pageIndicator = document.getElementById('pageIndicator');

    const btnExportMenu = document.getElementById('btnExportMenu');
    const exportDropdown = document.getElementById('exportDropdown');
    const exportCSV = document.getElementById('exportCSV');
    const exportJSON = document.getElementById('exportJSON');
    const exportHTML = document.getElementById('exportHTML');
    const btnRunPythonCli = document.getElementById('btnRunPythonCli');

    // Load initial preset (Sales)
    loadPresetData('sales');

    // Event Listeners for Preset Loaders
    btnLoadSales.addEventListener('click', () => setPresetActive(btnLoadSales, 'sales'));
    btnLoadCustomers.addEventListener('click', () => setPresetActive(btnLoadCustomers, 'customers'));
    btnLoadInventory.addEventListener('click', () => setPresetActive(btnLoadInventory, 'inventory'));

    function setPresetActive(btn, presetKey) {
        document.querySelectorAll('.btn-preset').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        loadPresetData(presetKey);
    }

    // Drag and Drop File Upload
    dropzone.addEventListener('click', () => fileInput.click());
    dropzone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropzone.classList.add('dragover');
    });
    dropzone.addEventListener('dragleave', () => dropzone.classList.remove('dragover'));
    dropzone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropzone.classList.remove('dragover');
        if (e.dataTransfer.files.length) {
            parseUploadedFile(e.dataTransfer.files[0]);
        }
    });
    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length) {
            parseUploadedFile(e.target.files[0]);
        }
    });

    function parseUploadedFile(file) {
        Papa.parse(file, {
            complete: function(results) {
                if (results.data && results.data.length > 1) {
                    document.querySelectorAll('.btn-preset').forEach(b => b.classList.remove('active'));
                    headers = results.data[0].map(h => String(h).trim());
                    rawDataset = results.data.slice(1).filter(r => r.some(cell => cell !== ""));
                    executeCleaningWorkflow();
                }
            }
        });
    }

    function loadPresetData(key) {
        const data = PRESETS[key];
        headers = [...data[0]];
        rawDataset = data.slice(1).map(row => [...row]);
        executeCleaningWorkflow();
    }

    // Execute Cleaning Trigger
    btnExecuteClean.addEventListener('click', () => executeCleaningWorkflow());

    // Core Processing Engine
    function executeCleaningWorkflow() {
        auditTrail = [];
        const nullStrategy = document.getElementById('nullStrategy').value;
        const doDedupe = document.getElementById('toggleDedupe').checked;
        const caseStyle = document.getElementById('caseStyle').value;
        const doISO = document.getElementById('toggleDateISO').checked;
        const doBounds = document.getElementById('toggleBounds').checked;

        // Step 1: Deep copy raw dataset
        let processed = rawDataset.map(row => [...row]);

        // Audit Step: Ingestion
        logAudit("Data Ingestion", `Ingested dataset with ${processed.length} rows and ${headers.length} columns.`, processed.length);

        // Step 2: Sanitize Null Placeholders
        let placeholderCount = 0;
        const nullStrings = ['n/a', 'na', 'null', 'none', '', 'nan', 'invalid_date', 'invalid'];
        processed = processed.map(row => {
            return row.map(cell => {
                if (cell === null || cell === undefined) return null;
                const str = String(cell).trim().toLowerCase();
                if (nullStrings.includes(str)) {
                    placeholderCount++;
                    return null;
                }
                return String(cell);
            });
        });
        if (placeholderCount > 0) {
            logAudit("Sanitize Nulls", `Converted ${placeholderCount} placeholder strings (e.g. 'N/A', 'null') to standard null values.`, placeholderCount);
        }

        // Step 3: Deduplication
        let dupesRemoved = 0;
        if (doDedupe) {
            const uniqueRows = [];
            const seen = new Set();
            processed.forEach(row => {
                const key = row.map(c => (c === null ? 'NULL' : String(c).trim().toLowerCase())).join('||');
                if (!seen.has(key)) {
                    seen.add(key);
                    uniqueRows.push(row);
                } else {
                    dupesRemoved++;
                }
            });
            processed = uniqueRows;
            if (dupesRemoved > 0) {
                logAudit("Deduplication", `Identified and removed ${dupesRemoved} duplicate rows.`, dupesRemoved);
            }
        }

        // Step 4: Text Normalization & Whitespace Trimming
        let stringsCleaned = 0;
        processed = processed.map(row => {
            return row.map((cell, colIdx) => {
                if (cell === null) return null;
                let val = String(cell).trim().replace(/\s+/g, ' ');
                if (caseStyle === 'title') {
                    val = val.replace(/\w\S*/g, (txt) => txt.charAt(0).toUpperCase() + txt.substr(1).toLowerCase());
                } else if (caseStyle === 'upper') {
                    val = val.toUpperCase();
                } else if (caseStyle === 'lower') {
                    val = val.toLowerCase();
                }
                if (val !== cell) stringsCleaned++;
                return val;
            });
        });
        if (stringsCleaned > 0) {
            logAudit("Text Normalization", `Trimmed whitespace and applied '${caseStyle}' casing across string cells.`, stringsCleaned);
        }

        // Step 5: Date Normalization (YYYY-MM-DD)
        if (doISO) {
            let datesFixed = 0;
            const dateColIndices = headers.reduce((acc, h, i) => {
                if (h.toLowerCase().includes('date') || h.toLowerCase().includes('signup') || h.toLowerCase().includes('restock')) acc.push(i);
                return acc;
            }, []);

            processed = processed.map(row => {
                return row.map((cell, colIdx) => {
                    if (!dateColIndices.includes(colIdx) || cell === null) return cell;
                    const d = parseFlexibleDate(cell);
                    if (d) {
                        datesFixed++;
                        return d;
                    }
                    return cell;
                });
            });
            if (datesFixed > 0) {
                logAudit("Date Standardization", `Converted ${datesFixed} date values into standardized ISO YYYY-MM-DD format.`, datesFixed);
            }
        }

        // Step 6: Fix Bounds & Outliers (e.g. Price < 0, Quantity < 0)
        if (doBounds) {
            let boundsFixed = 0;
            const numericColIndices = headers.reduce((acc, h, i) => {
                if (h.toLowerCase().includes('price') || h.toLowerCase().includes('qty') || h.toLowerCase().includes('quantity') || h.toLowerCase().includes('spend') || h.toLowerCase().includes('cost')) acc.push(i);
                return acc;
            }, []);

            processed = processed.map(row => {
                return row.map((cell, colIdx) => {
                    if (!numericColIndices.includes(colIdx) || cell === null) return cell;
                    const num = parseFloat(cell);
                    if (!isNaN(num) && num < 0) {
                        boundsFixed++;
                        return Math.abs(num).toFixed(2);
                    }
                    return cell;
                });
            });
            if (boundsFixed > 0) {
                logAudit("Boundary Enforcement", `Corrected ${boundsFixed} invalid negative numerical values using absolute value formatting.`, boundsFixed);
            }
        }

        // Step 7: Missing Value Imputation
        let nullsImputed = 0;
        headers.forEach((h, colIdx) => {
            const colValues = processed.map(r => r[colIdx]);
            const nullIndices = colValues.reduce((acc, val, i) => (val === null ? (acc.push(i), acc) : acc), []);
            
            if (nullIndices.length > 0) {
                const validNumbers = colValues.map(v => parseFloat(v)).filter(v => !isNaN(v));
                const isNumericCol = validNumbers.length > (colValues.length * 0.4);

                let fillVal = "N/A";
                if (isNumericCol && validNumbers.length > 0) {
                    if (nullStrategy === 'mean') {
                        fillVal = (validNumbers.reduce((a, b) => a + b, 0) / validNumbers.length).toFixed(2);
                    } else if (nullStrategy === 'zero') {
                        fillVal = "0.00";
                    } else { // median default
                        validNumbers.sort((a, b) => a - b);
                        const mid = Math.floor(validNumbers.length / 2);
                        fillVal = (validNumbers.length % 2 !== 0 ? validNumbers[mid] : (validNumbers[mid - 1] + validNumbers[mid]) / 2).toFixed(2);
                    }
                } else {
                    // Categorical mode
                    const modeMap = {};
                    colValues.forEach(v => { if (v !== null) modeMap[v] = (modeMap[v] || 0) + 1; });
                    let maxFreq = 0;
                    for (let k in modeMap) {
                        if (modeMap[k] > maxFreq) { maxFreq = modeMap[k]; fillVal = k; }
                    }
                }

                if (nullStrategy === 'drop') {
                    processed = processed.filter((_, i) => !nullIndices.includes(i));
                    logAudit("Drop Missing Rows", `Dropped ${nullIndices.length} rows missing values in '${h}'.`, nullIndices.length);
                } else {
                    nullIndices.forEach(idx => {
                        if (processed[idx]) {
                            processed[idx][colIdx] = fillVal;
                            nullsImputed++;
                        }
                    });
                    logAudit("Impute Missing Values", `Imputed ${nullIndices.length} missing values in '${h}' with fill value '${fillVal}'.`, nullIndices.length);
                }
            }
        });

        cleanedDataset = processed;
        updateDashboardMetrics(dupesRemoved, placeholderCount + nullsImputed);
        renderTable();
        renderAuditTimeline();
        renderCharts();
    }

    function parseFlexibleDate(str) {
        if (!str) return null;
        const cleanStr = String(str).trim();
        const d = new Date(cleanStr);
        if (!isNaN(d.getTime()) && d.getFullYear() > 2000 && d.getFullYear() < 2100) {
            return d.toISOString().split('T')[0];
        }
        return null;
    }

    function logAudit(action, details, count) {
        auditTrail.push({
            action,
            details,
            count,
            time: new Date().toLocaleTimeString()
        });
    }

    // Update KPI Scorecards
    function updateDashboardMetrics(dupesRemoved, nullsFixed) {
        const rawCount = rawDataset.length;
        const cleanCount = cleanedDataset.length;

        document.getElementById('kpiRawRows').textContent = rawCount.toLocaleString();
        document.getElementById('kpiCleanRows').textContent = cleanCount.toLocaleString();
        document.getElementById('kpiNullsFixed').textContent = nullsFixed.toLocaleString();
        document.getElementById('kpiDupesRemoved').textContent = dupesRemoved.toLocaleString();

        const droppedRows = Math.max(0, rawCount - cleanCount);
        document.getElementById('kpiCleanSub').textContent = `${droppedRows} rows filtered/dropped`;

        // Calculate Data Health Score
        const totalCells = Math.max(1, rawCount * headers.length);
        const healthScore = Math.max(0, Math.min(100, Math.round(100 - ((nullsFixed + dupesRemoved * 2) / totalCells * 100))));
        
        document.getElementById('headerScoreVal').textContent = `${healthScore}%`;
    }

    // Render Data Table with Pagination & Diff Highlighting
    function renderTable() {
        tableHeader.innerHTML = '';
        tableBody.innerHTML = '';

        if (!headers.length) return;

        // Render Header
        const trH = document.createElement('tr');
        headers.forEach(h => {
            const th = document.createElement('th');
            th.textContent = h;
            trH.appendChild(th);
        });
        tableHeader.appendChild(trH);

        // Target Dataset based on Tab
        let targetData = (currentTab === 'raw') ? rawDataset : cleanedDataset;
        
        // Search Filter
        const query = searchInput.value.toLowerCase().trim();
        if (query) {
            targetData = targetData.filter(row => row.some(cell => String(cell).toLowerCase().includes(query)));
        }

        const totalRecords = targetData.length;
        const totalPages = Math.max(1, Math.ceil(totalRecords / rowsPerPage));
        if (currentPage > totalPages) currentPage = totalPages;

        const startIdx = (currentPage - 1) * rowsPerPage;
        const pageData = targetData.slice(startIdx, startIdx + rowsPerPage);

        pageData.forEach((row, rowIdx) => {
            const tr = document.createElement('tr');
            const actualRowIdx = startIdx + rowIdx;

            row.forEach((cell, colIdx) => {
                const td = document.createElement('td');
                const valStr = cell === null ? 'null' : String(cell);
                td.textContent = valStr;

                // Diff Highlighting Logic
                if (currentTab === 'diff') {
                    const rawVal = rawDataset[actualRowIdx] ? rawDataset[actualRowIdx][colIdx] : null;
                    if (rawVal === null || String(rawVal).trim().toLowerCase() === 'n/a' || String(rawVal).trim() === '') {
                        td.classList.add('diff-null-fixed');
                    } else if (String(rawVal) !== String(cell)) {
                        td.classList.add('diff-modified');
                    }
                }
                tr.appendChild(td);
            });
            tableBody.appendChild(tr);
        });

        // Pagination Controls
        recordCountInfo.textContent = `Showing ${pageData.length} of ${totalRecords} records`;
        pageIndicator.textContent = `Page ${currentPage} of ${totalPages}`;
        btnPrevPage.disabled = (currentPage <= 1);
        btnNextPage.disabled = (currentPage >= totalPages);
    }

    // Pagination Click Listeners
    btnPrevPage.addEventListener('click', () => { if (currentPage > 1) { currentPage--; renderTable(); } });
    btnNextPage.addEventListener('click', () => { currentPage++; renderTable(); });
    searchInput.addEventListener('input', () => { currentPage = 1; renderTable(); });

    // Tab Buttons
    tabCleaned.addEventListener('click', () => setTab('cleaned', tabCleaned));
    tabRaw.addEventListener('click', () => setTab('raw', tabRaw));
    tabDiff.addEventListener('click', () => setTab('diff', tabDiff));

    function setTab(tab, btn) {
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        currentTab = tab;
        currentPage = 1;
        renderTable();
    }

    // Render Audit Trail
    function renderAuditTimeline() {
        const container = document.getElementById('auditTimeline');
        container.innerHTML = '';

        document.getElementById('auditCountBadge').textContent = `${auditTrail.length} Transformation Events`;

        auditTrail.forEach(item => {
            const div = document.createElement('div');
            div.className = 'audit-item';
            div.innerHTML = `
                <div>
                    <div class="audit-action">${item.action}</div>
                    <div class="audit-details">${item.details}</div>
                </div>
                <div class="audit-meta">${item.time}</div>
            `;
            container.appendChild(div);
        });
    }

    // Render Analytics Charts (Chart.js)
    function renderCharts() {
        // 1. Missing Values Chart by Column
        const nullCounts = headers.map((h, colIdx) => {
            return rawDataset.filter(r => r[colIdx] === null || ['n/a','null',''].includes(String(r[colIdx]).trim().toLowerCase())).length;
        });

        const ctxNull = document.getElementById('nullChart').getContext('2d');
        if (nullChartInstance) nullChartInstance.destroy();
        
        nullChartInstance = new Chart(ctxNull, {
            type: 'bar',
            data: {
                labels: headers,
                datasets: [{
                    label: 'Raw Missing/Placeholder Values',
                    data: nullCounts,
                    backgroundColor: 'rgba(239, 68, 68, 0.7)',
                    borderColor: '#ef4444',
                    borderWidth: 1,
                    borderRadius: 6
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                    x: { ticks: { color: '#94a3b8', font: { size: 11 } }, grid: { display: false } },
                    y: { ticks: { color: '#94a3b8', stepSize: 1 }, grid: { color: 'rgba(255,255,255,0.05)' } }
                }
            }
        });

        // 2. Category Distribution Chart (using 3rd column or categorical)
        const catColIdx = 3 < headers.length ? 3 : 2;
        const catCounts = {};
        cleanedDataset.forEach(r => {
            const cat = r[catColIdx] ? String(r[catColIdx]) : 'Other';
            catCounts[cat] = (catCounts[cat] || 0) + 1;
        });

        const ctxCat = document.getElementById('categoryChart').getContext('2d');
        if (categoryChartInstance) categoryChartInstance.destroy();

        categoryChartInstance = new Chart(ctxCat, {
            type: 'doughnut',
            data: {
                labels: Object.keys(catCounts),
                datasets: [{
                    data: Object.values(catCounts),
                    backgroundColor: ['#6366f1', '#10b981', '#f59e0b', '#3b82f6', '#8b5cf6', '#ec4899'],
                    borderWidth: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { position: 'right', labels: { color: '#94a3b8', font: { size: 11 } } }
                }
            }
        });
    }

    // Export Hub Actions
    btnExportMenu.addEventListener('click', () => exportDropdown.classList.toggle('show'));
    window.addEventListener('click', (e) => {
        if (!e.target.closest('.export-dropdown')) exportDropdown.classList.remove('show');
    });

    // CSV Download
    exportCSV.addEventListener('click', (e) => {
        e.preventDefault();
        const csvContent = "data:text/csv;charset=utf-8," 
            + [headers.join(',')].concat(cleanedDataset.map(r => r.join(','))).join('\n');
        const encodedUri = encodeURI(csvContent);
        const link = document.createElement('a');
        link.setAttribute('href', encodedUri);
        link.setAttribute('download', 'cleaned_dataset.csv');
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    });

    // JSON Download
    exportJSON.addEventListener('click', (e) => {
        e.preventDefault();
        const jsonObjects = cleanedDataset.map(row => {
            const obj = {};
            headers.forEach((h, i) => obj[h] = row[i]);
            return obj;
        });
        const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(jsonObjects, null, 2));
        const link = document.createElement('a');
        link.setAttribute('href', dataStr);
        link.setAttribute('download', 'cleaned_dataset.json');
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    });

    // Printable Executive HTML Report Export
    exportHTML.addEventListener('click', (e) => {
        e.preventDefault();
        const reportWin = window.open('', '_blank');
        reportWin.document.write(`
            <html>
            <head>
                <title>Executive Data Cleaning Summary</title>
                <style>
                    body { font-family: system-ui, sans-serif; padding: 40px; background: #0f172a; color: #f8fafc; }
                    h1 { color: #6366f1; border-bottom: 2px solid #334155; padding-bottom: 10px; }
                    table { width: 100%; border-collapse: collapse; margin-top: 20px; }
                    th, td { padding: 10px; border: 1px solid #334155; text-align: left; font-size: 13px; }
                    th { background: #1e293b; color: #94a3b8; }
                    .kpi { display: inline-block; background: #1e293b; padding: 15px 25px; margin-right: 15px; border-radius: 8px; text-align: center; }
                    .kpi-val { font-size: 24px; font-weight: bold; color: #10b981; }
                </style>
            </head>
            <body>
                <h1>⚡ Data Cleaning & Reporting Executive Summary</h1>
                <div>
                    <div class="kpi"><div>Total Records</div><div class="kpi-val">${cleanedDataset.length}</div></div>
                    <div class="kpi"><div>Clean Score</div><div class="kpi-val">${document.getElementById('headerScoreVal').textContent}</div></div>
                </div>
                <h2>Transformation Audit Log</h2>
                <table>
                    <thead><tr><th>Action</th><th>Transformation Details</th><th>Timestamp</th></tr></thead>
                    <tbody>
                        ${auditTrail.map(a => `<tr><td><strong>${a.action}</strong></td><td>${a.details}</td><td>${a.time}</td></tr>`).join('')}
                    </tbody>
                </table>
            </body>
            </html>
        `);
        reportWin.document.close();
    });

    // CLI Notice Sync Button
    btnRunPythonCli.addEventListener('click', () => {
        alert("Python Automation Pipeline active!\nYou can run 'python run_pipeline.py' in terminal for background automated batch processing.");
    });
});
