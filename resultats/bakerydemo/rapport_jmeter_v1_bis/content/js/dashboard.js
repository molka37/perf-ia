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
    createTable($("#apdexTable"), {"supportsControllersDiscrimination": true, "overall": {"data": [0.0, 500, 1500, "Total"], "isController": false}, "titles": ["Apdex", "T (Toleration threshold)", "F (Frustration threshold)", "Label"], "items": [{"data": [0.0, 500, 1500, "GET /api/v2/pages/ (blog)"], "isController": false}, {"data": [0.0, 500, 1500, "GET /api/v2/images/"], "isController": false}, {"data": [0.0, 500, 1500, "GET /breads/"], "isController": false}, {"data": [0.0, 500, 1500, "GET /locations/{boulangerie}/"], "isController": false}, {"data": [0.0, 500, 1500, "GET / (accueil)"], "isController": false}, {"data": [0.0, 500, 1500, "GET /breads/{pain}/"], "isController": false}, {"data": [0.0, 500, 1500, "GET /blog/{article}/"], "isController": false}, {"data": [0.0, 500, 1500, "GET /blog/"], "isController": false}, {"data": [0.0, 500, 1500, "GET /locations/"], "isController": false}, {"data": [0.0, 500, 1500, "GET /search/?q="], "isController": false}]}, function(index, item){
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
    createTable($("#statisticsTable"), {"supportsControllersDiscrimination": true, "overall": {"data": ["Total", 1262, 1262, 100.0, 5.546751188589545, 3, 22, 5.0, 8.0, 9.0, 11.0, 10.573322050654758, 4.617761081252042, 1.9337094415283562], "isController": false}, "titles": ["Label", "#Samples", "FAIL", "Error %", "Average", "Min", "Max", "Median", "90th pct", "95th pct", "99th pct", "Transactions/s", "Received", "Sent"], "items": [{"data": ["GET /api/v2/pages/ (blog)", 93, 93, 100.0, 5.172043010752691, 3, 9, 5.0, 8.0, 9.0, 9.0, 0.8073757683091989, 0.3618998805214085, 0.16872892033024273], "isController": false}, {"data": ["GET /api/v2/images/", 107, 107, 100.0, 5.457943925233643, 3, 13, 5.0, 8.0, 9.0, 12.760000000000005, 0.9554253875276805, 0.4282619656984427, 0.17447709713640258], "isController": false}, {"data": ["GET /breads/", 92, 92, 100.0, 5.67391304347826, 3, 13, 5.0, 8.0, 9.349999999999994, 13.0, 0.8108798928228316, 0.3523843284239844, 0.14808060542760695], "isController": false}, {"data": ["GET /locations/{boulangerie}/", 108, 108, 100.0, 5.555555555555553, 3, 10, 5.0, 8.0, 8.0, 10.0, 0.935064935064935, 0.406351461038961, 0.17284733495670995], "isController": false}, {"data": ["GET / (accueil)", 96, 96, 100.0, 5.531249999999998, 3, 10, 5.0, 8.0, 9.0, 10.0, 0.8257425231594974, 0.35884318633396123, 0.13950532861971976], "isController": false}, {"data": ["GET /breads/{pain}/", 176, 176, 100.0, 5.5227272727272725, 3, 12, 5.0, 8.0, 9.0, 11.22999999999999, 1.5043892265216983, 0.6537628962911677, 0.27597942897316885], "isController": false}, {"data": ["GET /blog/{article}/", 103, 103, 100.0, 5.621359223300969, 3, 11, 5.0, 8.0, 9.0, 10.959999999999994, 0.9092514124293786, 0.3951336704405014, 0.17117430261299435], "isController": false}, {"data": ["GET /blog/", 197, 197, 100.0, 5.7258883248730985, 3, 22, 5.0, 8.0, 9.0, 16.12000000000006, 1.6585004461955515, 0.7207350571845903, 0.2882940228738361], "isController": false}, {"data": ["GET /locations/", 97, 97, 100.0, 5.814432989690723, 3, 11, 5.0, 9.0, 10.0, 11.0, 0.8179855629764555, 0.3554722417231667, 0.14618296682098766], "isController": false}, {"data": ["GET /search/?q=", 193, 193, 100.0, 5.38341968911917, 3, 13, 5.0, 8.0, 9.0, 13.0, 1.6533456691766681, 0.7184949441246262, 0.3048489930011222], "isController": false}]}, function(index, item){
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
    createTable($("#errorsTable"), {"supportsControllersDiscrimination": false, "titles": ["Type of error", "Number of errors", "% in errors", "% in all samples"], "items": [{"data": ["500/Internal Server Error", 1262, 100.0, 100.0], "isController": false}]}, function(index, item){
        switch(index){
            case 2:
            case 3:
                item = item.toFixed(2) + '%';
                break;
        }
        return item;
    }, [[1, 1]]);

        // Create top5 errors by sampler
    createTable($("#top5ErrorsBySamplerTable"), {"supportsControllersDiscrimination": false, "overall": {"data": ["Total", 1262, 1262, "500/Internal Server Error", 1262, "", "", "", "", "", "", "", ""], "isController": false}, "titles": ["Sample", "#Samples", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors"], "items": [{"data": ["GET /api/v2/pages/ (blog)", 93, 93, "500/Internal Server Error", 93, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /api/v2/images/", 107, 107, "500/Internal Server Error", 107, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /breads/", 92, 92, "500/Internal Server Error", 92, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /locations/{boulangerie}/", 108, 108, "500/Internal Server Error", 108, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET / (accueil)", 96, 96, "500/Internal Server Error", 96, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /breads/{pain}/", 176, 176, "500/Internal Server Error", 176, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /blog/{article}/", 103, 103, "500/Internal Server Error", 103, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /blog/", 197, 197, "500/Internal Server Error", 197, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /locations/", 97, 97, "500/Internal Server Error", 97, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /search/?q=", 193, 193, "500/Internal Server Error", 193, "", "", "", "", "", "", "", ""], "isController": false}]}, function(index, item){
        return item;
    }, [[0, 0]], 0);

});
