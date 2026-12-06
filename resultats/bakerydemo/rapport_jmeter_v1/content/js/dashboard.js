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
    createTable($("#apdexTable"), {"supportsControllersDiscrimination": true, "overall": {"data": [0.0, 500, 1500, "Total"], "isController": false}, "titles": ["Apdex", "T (Toleration threshold)", "F (Frustration threshold)", "Label"], "items": [{"data": [0.0, 500, 1500, "GET /api/v2/pages/ (blog)"], "isController": false}, {"data": [0.0, 500, 1500, "GET /api/v2/images/"], "isController": false}, {"data": [0.0, 500, 1500, "GET /breads/"], "isController": false}, {"data": [0.0, 500, 1500, "GET /locations/{boulangerie}/"], "isController": false}, {"data": [0.0, 500, 1500, "GET / (accueil)"], "isController": false}, {"data": [0.0, 500, 1500, "GET /breads/{pain}/"], "isController": false}, {"data": [0.0, 500, 1500, "GET /blog/{article}/"], "isController": false}, {"data": [0.0, 500, 1500, "GET /blog/"], "isController": false}, {"data": [0.0, 500, 1500, "GET /search/?q="], "isController": false}, {"data": [0.0, 500, 1500, "GET /locations/"], "isController": false}]}, function(index, item){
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
    createTable($("#statisticsTable"), {"supportsControllersDiscrimination": true, "overall": {"data": ["Total", 1243, 1243, 100.0, 7.281576830249396, 3, 134, 5.0, 11.0, 19.799999999999955, 34.0, 10.438097797334633, 4.55904934740895, 1.9076029822686698], "isController": false}, "titles": ["Label", "#Samples", "FAIL", "Error %", "Average", "Min", "Max", "Median", "90th pct", "95th pct", "99th pct", "Transactions/s", "Received", "Sent"], "items": [{"data": ["GET /api/v2/pages/ (blog)", 80, 80, 100.0, 7.900000000000004, 3, 31, 6.0, 18.900000000000006, 25.700000000000017, 31.0, 0.6835386797450401, 0.3063908730497787, 0.14284890377484236], "isController": false}, {"data": ["GET /api/v2/images/", 120, 120, 100.0, 7.250000000000002, 3, 41, 6.0, 17.900000000000006, 19.94999999999999, 37.00999999999985, 1.0277228231545952, 0.4606687263944914, 0.18767985149405206], "isController": false}, {"data": ["GET /breads/", 104, 104, 100.0, 7.971153846153842, 3, 65, 6.0, 10.0, 21.75, 63.60000000000008, 0.9047805472182348, 0.39319076514854934, 0.165228478837705], "isController": false}, {"data": ["GET /locations/{boulangerie}/", 91, 91, 100.0, 7.010989010989008, 3, 44, 5.0, 11.0, 20.0, 44.0, 0.7770074114553093, 0.3376643536109498, 0.14359594600652345], "isController": false}, {"data": ["GET / (accueil)", 86, 86, 100.0, 6.6627906976744224, 3, 24, 5.0, 10.599999999999994, 18.949999999999974, 24.0, 0.725530227614018, 0.3152938977424199, 0.12257493103244638], "isController": false}, {"data": ["GET /breads/{pain}/", 190, 190, 100.0, 7.152631578947366, 3, 39, 6.0, 11.0, 20.0, 28.990000000000038, 1.6509392975687747, 0.7174492064629929, 0.30290697011365414], "isController": false}, {"data": ["GET /blog/{article}/", 94, 94, 100.0, 8.297872340425531, 3, 110, 5.0, 17.0, 21.25, 110.0, 0.807726679040352, 0.35101403532515296, 0.15246411684969408], "isController": false}, {"data": ["GET /blog/", 192, 192, 100.0, 7.166666666666668, 3, 47, 5.0, 11.700000000000017, 19.349999999999994, 35.83999999999992, 1.6268291236305403, 0.706971640640225, 0.28278865625609], "isController": false}, {"data": ["GET /search/?q=", 196, 196, 100.0, 6.484693877551022, 3, 37, 5.0, 11.0, 18.0, 23.420000000000016, 1.6791460343025548, 0.729707016859997, 0.30951892680294024], "isController": false}, {"data": ["GET /locations/", 90, 90, 100.0, 8.033333333333335, 3, 134, 5.0, 10.900000000000006, 18.450000000000003, 134.0, 0.7989063859250448, 0.34718099778969236, 0.14277330920340156], "isController": false}]}, function(index, item){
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
    createTable($("#errorsTable"), {"supportsControllersDiscrimination": false, "titles": ["Type of error", "Number of errors", "% in errors", "% in all samples"], "items": [{"data": ["500/Internal Server Error", 1243, 100.0, 100.0], "isController": false}]}, function(index, item){
        switch(index){
            case 2:
            case 3:
                item = item.toFixed(2) + '%';
                break;
        }
        return item;
    }, [[1, 1]]);

        // Create top5 errors by sampler
    createTable($("#top5ErrorsBySamplerTable"), {"supportsControllersDiscrimination": false, "overall": {"data": ["Total", 1243, 1243, "500/Internal Server Error", 1243, "", "", "", "", "", "", "", ""], "isController": false}, "titles": ["Sample", "#Samples", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors"], "items": [{"data": ["GET /api/v2/pages/ (blog)", 80, 80, "500/Internal Server Error", 80, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /api/v2/images/", 120, 120, "500/Internal Server Error", 120, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /breads/", 104, 104, "500/Internal Server Error", 104, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /locations/{boulangerie}/", 91, 91, "500/Internal Server Error", 91, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET / (accueil)", 86, 86, "500/Internal Server Error", 86, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /breads/{pain}/", 190, 190, "500/Internal Server Error", 190, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /blog/{article}/", 94, 94, "500/Internal Server Error", 94, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /blog/", 192, 192, "500/Internal Server Error", 192, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /search/?q=", 196, 196, "500/Internal Server Error", 196, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /locations/", 90, 90, "500/Internal Server Error", 90, "", "", "", "", "", "", "", ""], "isController": false}]}, function(index, item){
        return item;
    }, [[0, 0]], 0);

});
