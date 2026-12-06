/*
   Licensed to the Apache Software Foundation (ASF) under one or more
   contributor license agreements.  See the NOTICE file distributed with
   this work for additional information regarding copyright ownership.
   The ASF licenses this file to You under the Apache License, Version 2.0
   (the "License"); you may not use this file except in compliance with
   the License.  You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

   Unless required by applicable law or agreed to in writing, software
   distributed under the License is distributed on an "AS IS" BASIS,
   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   See the License for the specific language governing permissions and
   limitations under the License.
*/
var showControllersOnly = false;
var seriesFilter = "";
var filtersOnlySampleSeries = true;

/*
 * Add header in statistics table to group metrics by category
 * format
 *
 */
function summaryTableHeader(header) {
    var newRow = header.insertRow(-1);
    newRow.className = "tablesorter-no-sort";
    var cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 1;
    cell.innerHTML = "Requests";
    newRow.appendChild(cell);

    cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 3;
    cell.innerHTML = "Executions";
    newRow.appendChild(cell);

    cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 7;
    cell.innerHTML = "Response Times (ms)";
    newRow.appendChild(cell);

    cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 1;
    cell.innerHTML = "Throughput";
    newRow.appendChild(cell);

    cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 2;
    cell.innerHTML = "Network (KB/sec)";
    newRow.appendChild(cell);
}

/*
 * Populates the table identified by id parameter with the specified data and
 * format
 *
 */
function createTable(table, info, formatter, defaultSorts, seriesIndex, headerCreator) {
    var tableRef = table[0];

    // Create header and populate it with data.titles array
    var header = tableRef.createTHead();

    // Call callback is available
    if(headerCreator) {
        headerCreator(header);
    }

    var newRow = header.insertRow(-1);
    for (var index = 0; index < info.titles.length; index++) {
        var cell = document.createElement('th');
        cell.innerHTML = info.titles[index];
        newRow.appendChild(cell);
    }

    var tBody;

    // Create overall body if defined
    if(info.overall){
        tBody = document.createElement('tbody');
        tBody.className = "tablesorter-no-sort";
        tableRef.appendChild(tBody);
        var newRow = tBody.insertRow(-1);
        var data = info.overall.data;
        for(var index=0;index < data.length; index++){
            var cell = newRow.insertCell(-1);
            cell.innerHTML = formatter ? formatter(index, data[index]): data[index];
        }
    }

    // Create regular body
    tBody = document.createElement('tbody');
    tableRef.appendChild(tBody);

    var regexp;
    if(seriesFilter) {
        regexp = new RegExp(seriesFilter, 'i');
    }
    // Populate body with data.items array
    for(var index=0; index < info.items.length; index++){
        var item = info.items[index];
        if((!regexp || filtersOnlySampleSeries && !info.supportsControllersDiscrimination || regexp.test(item.data[seriesIndex]))
                &&
                (!showControllersOnly || !info.supportsControllersDiscrimination || item.isController)){
            if(item.data.length > 0) {
                var newRow = tBody.insertRow(-1);
                for(var col=0; col < item.data.length; col++){
                    var cell = newRow.insertCell(-1);
                    cell.innerHTML = formatter ? formatter(col, item.data[col]) : item.data[col];
                }
            }
        }
    }

    // Add support of columns sort
    table.tablesorter({sortList : defaultSorts});
}

$(document).ready(function() {

    // Customize table sorter default options
    $.extend( $.tablesorter.defaults, {
        theme: 'blue',
        cssInfoBlock: "tablesorter-no-sort",
        widthFixed: true,
        widgets: ['zebra']
    });

    var data = {"OkPercent": 0.0, "KoPercent": 100.0};
    var dataset = [
        {
            "label" : "FAIL",
            "data" : data.KoPercent,
            "color" : "#FF6347"
        },
        {
            "label" : "PASS",
            "data" : data.OkPercent,
            "color" : "#9ACD32"
        }];
    $.plot($("#flot-requests-summary"), dataset, {
        series : {
            pie : {
                show : true,
                radius : 1,
                label : {
                    show : true,
                    radius : 3 / 4,
                    formatter : function(label, series) {
                        return '<div style="font-size:8pt;text-align:center;padding:2px;color:white;">'
                            + label
                            + '<br/>'
                            + Math.round10(series.percent, -2)
                            + '%</div>';
                    },
                    background : {
                        opacity : 0.5,
                        color : '#000'
                    }
                }
            }
        },
        legend : {
            show : true
        }
    });

    // Creates APDEX table
    createTable($("#apdexTable"), {"supportsControllersDiscrimination": true, "overall": {"data": [0.0, 500, 1500, "Total"], "isController": false}, "titles": ["Apdex", "T (Toleration threshold)", "F (Frustration threshold)", "Label"], "items": [{"data": [0.0, 500, 1500, "GET /api/v2/pages/ (blog)"], "isController": false}, {"data": [0.0, 500, 1500, "GET /breads/"], "isController": false}, {"data": [0.0, 500, 1500, "GET /api/v2/images/"], "isController": false}, {"data": [0.0, 500, 1500, "GET /locations/{boulangerie}/"], "isController": false}, {"data": [0.0, 500, 1500, "GET /breads/{pain}/"], "isController": false}, {"data": [0.0, 500, 1500, "GET / (accueil)"], "isController": false}, {"data": [0.0, 500, 1500, "GET /blog/{article}/"], "isController": false}, {"data": [0.0, 500, 1500, "GET /blog/"], "isController": false}, {"data": [0.0, 500, 1500, "GET /search/?q="], "isController": false}, {"data": [0.0, 500, 1500, "GET /locations/"], "isController": false}]}, function(index, item){
        switch(index){
            case 0:
                item = item.toFixed(3);
                break;
            case 1:
            case 2:
                item = formatDuration(item);
                break;
        }
        return item;
    }, [[0, 0]], 3);

    // Create statistics table
    createTable($("#statisticsTable"), {"supportsControllersDiscrimination": true, "overall": {"data": ["Total", 1224, 1224, 100.0, 9.165849673202624, 3, 51, 9.0, 12.0, 14.0, 18.75, 10.29791601813914, 4.497368599559142, 1.8825811991519363], "isController": false}, "titles": ["Label", "#Samples", "FAIL", "Error %", "Average", "Min", "Max", "Median", "90th pct", "95th pct", "99th pct", "Transactions/s", "Received", "Sent"], "items": [{"data": ["GET /api/v2/pages/ (blog)", 86, 86, 100.0, 8.953488372093023, 4, 26, 9.0, 13.0, 14.0, 26.0, 0.7615471805043922, 0.3413575740737461, 0.1591514615507226], "isController": false}, {"data": ["GET /breads/", 103, 103, 100.0, 8.932038834951452, 4, 30, 9.0, 12.600000000000009, 14.0, 29.47999999999992, 0.8937403467365461, 0.3883930217751592, 0.16321234847630287], "isController": false}, {"data": ["GET /api/v2/images/", 107, 107, 100.0, 8.878504672897193, 4, 18, 9.0, 13.0, 14.599999999999994, 17.92, 0.9556301800514432, 0.4283537623472778, 0.17451449577111317], "isController": false}, {"data": ["GET /locations/{boulangerie}/", 112, 112, 100.0, 9.544642857142861, 3, 37, 10.0, 12.0, 14.349999999999994, 34.66000000000008, 0.9575677778442755, 0.4161305284577174, 0.17706420780503238], "isController": false}, {"data": ["GET /breads/{pain}/", 168, 168, 100.0, 9.53571428571428, 3, 51, 9.5, 12.099999999999994, 15.549999999999983, 33.06000000000006, 1.428182807399347, 0.6206458489186616, 0.2620477022621395], "isController": false}, {"data": ["GET / (accueil)", 100, 100, 100.0, 9.299999999999997, 4, 22, 10.0, 13.0, 15.0, 21.969999999999985, 0.8549127561532345, 0.3715197036017474, 0.1444335027485445], "isController": false}, {"data": ["GET /blog/{article}/", 102, 102, 100.0, 9.42156862745098, 4, 15, 10.0, 13.0, 14.0, 15.0, 0.8843342783572191, 0.3843054237001587, 0.16665088465940125], "isController": false}, {"data": ["GET /blog/", 173, 173, 100.0, 8.878612716763, 4, 18, 9.0, 12.0, 13.0, 16.519999999999982, 1.520785534077024, 0.6608882447893316, 0.26435529791573265], "isController": false}, {"data": ["GET /search/?q=", 166, 166, 100.0, 8.57831325301205, 4, 28, 9.0, 11.0, 12.0, 25.990000000000038, 1.3966362940340074, 0.6069366707472004, 0.257399648316885], "isController": false}, {"data": ["GET /locations/", 107, 107, 100.0, 9.878504672897192, 4, 48, 10.0, 12.0, 13.0, 45.28000000000006, 0.9190702788132827, 0.3994006582733504, 0.16424791115510814], "isController": false}]}, function(index, item){
        switch(index){
            // Errors pct
            case 3:
                item = item.toFixed(2) + '%';
                break;
            // Mean
            case 4:
            // Mean
            case 7:
            // Median
            case 8:
            // Percentile 1
            case 9:
            // Percentile 2
            case 10:
            // Percentile 3
            case 11:
            // Throughput
            case 12:
            // Kbytes/s
            case 13:
            // Sent Kbytes/s
                item = item.toFixed(2);
                break;
        }
        return item;
    }, [[0, 0]], 0, summaryTableHeader);

    // Create error table
    createTable($("#errorsTable"), {"supportsControllersDiscrimination": false, "titles": ["Type of error", "Number of errors", "% in errors", "% in all samples"], "items": [{"data": ["500/Internal Server Error", 1224, 100.0, 100.0], "isController": false}]}, function(index, item){
        switch(index){
            case 2:
            case 3:
                item = item.toFixed(2) + '%';
                break;
        }
        return item;
    }, [[1, 1]]);

        // Create top5 errors by sampler
    createTable($("#top5ErrorsBySamplerTable"), {"supportsControllersDiscrimination": false, "overall": {"data": ["Total", 1224, 1224, "500/Internal Server Error", 1224, "", "", "", "", "", "", "", ""], "isController": false}, "titles": ["Sample", "#Samples", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors"], "items": [{"data": ["GET /api/v2/pages/ (blog)", 86, 86, "500/Internal Server Error", 86, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /breads/", 103, 103, "500/Internal Server Error", 103, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /api/v2/images/", 107, 107, "500/Internal Server Error", 107, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /locations/{boulangerie}/", 112, 112, "500/Internal Server Error", 112, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /breads/{pain}/", 168, 168, "500/Internal Server Error", 168, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET / (accueil)", 100, 100, "500/Internal Server Error", 100, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /blog/{article}/", 102, 102, "500/Internal Server Error", 102, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /blog/", 173, 173, "500/Internal Server Error", 173, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /search/?q=", 166, 166, "500/Internal Server Error", 166, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /locations/", 107, 107, "500/Internal Server Error", 107, "", "", "", "", "", "", "", ""], "isController": false}]}, function(index, item){
        return item;
    }, [[0, 0]], 0);

});
