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
    createTable($("#apdexTable"), {"supportsControllersDiscrimination": true, "overall": {"data": [0.0, 500, 1500, "Total"], "isController": false}, "titles": ["Apdex", "T (Toleration threshold)", "F (Frustration threshold)", "Label"], "items": [{"data": [0.0, 500, 1500, "GET /api/v2/images/"], "isController": false}, {"data": [0.0, 500, 1500, "GET /api/v2/pages/ (blog)"], "isController": false}, {"data": [0.0, 500, 1500, "GET /breads/"], "isController": false}, {"data": [0.0, 500, 1500, "GET /locations/{boulangerie}/"], "isController": false}, {"data": [0.0, 500, 1500, "GET / (accueil)"], "isController": false}, {"data": [0.0, 500, 1500, "GET /breads/{pain}/"], "isController": false}, {"data": [0.0, 500, 1500, "GET /blog/{article}/"], "isController": false}, {"data": [0.0, 500, 1500, "GET /blog/"], "isController": false}, {"data": [0.0, 500, 1500, "GET /search/?q="], "isController": false}, {"data": [0.0, 500, 1500, "GET /locations/"], "isController": false}]}, function(index, item){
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
    createTable($("#statisticsTable"), {"supportsControllersDiscrimination": true, "overall": {"data": ["Total", 1238, 1238, 100.0, 5.704361873990302, 3, 42, 5.0, 8.0, 9.0, 11.0, 10.408259348937314, 4.543120738540826, 1.9026154114541296], "isController": false}, "titles": ["Label", "#Samples", "FAIL", "Error %", "Average", "Min", "Max", "Median", "90th pct", "95th pct", "99th pct", "Transactions/s", "Received", "Sent"], "items": [{"data": ["GET /api/v2/images/", 87, 87, 100.0, 5.195402298850576, 3, 21, 5.0, 7.200000000000003, 9.0, 21.0, 0.7446844934433526, 0.3337990063383778, 0.13599218776748725], "isController": false}, {"data": ["GET /api/v2/pages/ (blog)", 87, 87, 100.0, 5.85057471264368, 3, 41, 5.0, 8.0, 9.0, 41.0, 0.7511072356663703, 0.33667795036217185, 0.1569696762037141], "isController": false}, {"data": ["GET /breads/", 105, 105, 100.0, 5.657142857142856, 3, 11, 5.0, 8.0, 9.0, 10.939999999999998, 0.9211091909152317, 0.4002867089426544, 0.16821036982534016], "isController": false}, {"data": ["GET /locations/{boulangerie}/", 94, 94, 100.0, 5.606382978723403, 3, 10, 5.0, 8.0, 9.25, 10.0, 0.7937915368310828, 0.34495823622053895, 0.14694742556093196], "isController": false}, {"data": ["GET / (accueil)", 97, 97, 100.0, 5.896907216494846, 3, 12, 6.0, 9.0, 10.0, 12.0, 0.8304794520547945, 0.3609017150042808, 0.14030561055222604], "isController": false}, {"data": ["GET /breads/{pain}/", 185, 185, 100.0, 5.843243243243243, 3, 12, 5.0, 9.0, 9.0, 11.139999999999986, 1.5888556803737677, 0.6904695095374282, 0.29202268306193957], "isController": false}, {"data": ["GET /blog/{article}/", 91, 91, 100.0, 6.307692307692306, 3, 42, 5.0, 9.0, 9.0, 42.0, 0.7834359261331841, 0.34045799524342474, 0.14749116213249538], "isController": false}, {"data": ["GET /blog/", 191, 191, 100.0, 5.738219895287958, 3, 12, 5.0, 8.0, 9.0, 11.079999999999984, 1.633009011473812, 0.7096572364314906, 0.2838628945725962], "isController": false}, {"data": ["GET /search/?q=", 204, 204, 100.0, 5.416666666666664, 3, 13, 5.0, 8.0, 9.0, 11.0, 1.7232203948202023, 0.7488604254833887, 0.3176263694956202], "isController": false}, {"data": ["GET /locations/", 97, 97, 100.0, 5.690721649484536, 3, 12, 5.0, 8.0, 10.0, 12.0, 0.829584523544806, 0.36051280564203, 0.14825582793818312], "isController": false}]}, function(index, item){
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
    createTable($("#errorsTable"), {"supportsControllersDiscrimination": false, "titles": ["Type of error", "Number of errors", "% in errors", "% in all samples"], "items": [{"data": ["500/Internal Server Error", 1238, 100.0, 100.0], "isController": false}]}, function(index, item){
        switch(index){
            case 2:
            case 3:
                item = item.toFixed(2) + '%';
                break;
        }
        return item;
    }, [[1, 1]]);

        // Create top5 errors by sampler
    createTable($("#top5ErrorsBySamplerTable"), {"supportsControllersDiscrimination": false, "overall": {"data": ["Total", 1238, 1238, "500/Internal Server Error", 1238, "", "", "", "", "", "", "", ""], "isController": false}, "titles": ["Sample", "#Samples", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors"], "items": [{"data": ["GET /api/v2/images/", 87, 87, "500/Internal Server Error", 87, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /api/v2/pages/ (blog)", 87, 87, "500/Internal Server Error", 87, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /breads/", 105, 105, "500/Internal Server Error", 105, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /locations/{boulangerie}/", 94, 94, "500/Internal Server Error", 94, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET / (accueil)", 97, 97, "500/Internal Server Error", 97, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /breads/{pain}/", 185, 185, "500/Internal Server Error", 185, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /blog/{article}/", 91, 91, "500/Internal Server Error", 91, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /blog/", 191, 191, "500/Internal Server Error", 191, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /search/?q=", 204, 204, "500/Internal Server Error", 204, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /locations/", 97, 97, "500/Internal Server Error", 97, "", "", "", "", "", "", "", ""], "isController": false}]}, function(index, item){
        return item;
    }, [[0, 0]], 0);

});
