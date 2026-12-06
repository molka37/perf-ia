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

    var data = {"OkPercent": 100.0, "KoPercent": 0.0};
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
    createTable($("#apdexTable"), {"supportsControllersDiscrimination": true, "overall": {"data": [0.8959810874704491, 500, 1500, "Total"], "isController": false}, "titles": ["Apdex", "T (Toleration threshold)", "F (Frustration threshold)", "Label"], "items": [{"data": [1.0, 500, 1500, "GET /api/v2/images/"], "isController": false}, {"data": [0.7971014492753623, 500, 1500, "GET /breads/"], "isController": false}, {"data": [0.788135593220339, 500, 1500, "GET /api/v2/pages/ (blog)"], "isController": false}, {"data": [0.9921875, 500, 1500, "GET /locations/{boulangerie}/"], "isController": false}, {"data": [0.996268656716418, 500, 1500, "GET /breads/{pain}/"], "isController": false}, {"data": [0.7244897959183674, 500, 1500, "GET / (accueil)"], "isController": false}, {"data": [0.9240506329113924, 500, 1500, "GET /blog/{article}/"], "isController": false}, {"data": [0.8043478260869565, 500, 1500, "GET /blog/"], "isController": false}, {"data": [0.914179104477612, 500, 1500, "GET /search/?q="], "isController": false}, {"data": [0.9583333333333334, 500, 1500, "GET /locations/"], "isController": false}]}, function(index, item){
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
    createTable($("#statisticsTable"), {"supportsControllersDiscrimination": true, "overall": {"data": ["Total", 846, 0, 0.0, 358.8321513002362, 43, 1013, 320.5, 646.0, 771.4499999999997, 933.1799999999998, 7.08768284713728, 148.69775412715103, 1.2973435065179875], "isController": false}, "titles": ["Label", "#Samples", "FAIL", "Error %", "Average", "Min", "Max", "Median", "90th pct", "95th pct", "99th pct", "Transactions/s", "Received", "Sent"], "items": [{"data": ["GET /api/v2/images/", 60, 0, 0.0, 196.36666666666665, 43, 431, 202.0, 305.2, 347.9, 431.0, 0.5241731169080774, 3.6446412035014766, 0.09572302037286182], "isController": false}, {"data": ["GET /breads/", 69, 0, 0.0, 480.4202898550725, 157, 965, 439.0, 756.0, 933.0, 965.0, 0.6006947164982109, 17.40665461196427, 0.10969717967301314], "isController": false}, {"data": ["GET /api/v2/pages/ (blog)", 59, 0, 0.0, 482.8813559322033, 164, 1013, 462.0, 789.0, 821.0, 1013.0, 0.5147713193850664, 17.765140288817246, 0.10757916244961348], "isController": false}, {"data": ["GET /locations/{boulangerie}/", 64, 0, 0.0, 238.20312499999997, 47, 523, 234.5, 386.0, 451.75, 523.0, 0.561674492079512, 12.972910107398308, 0.1039684030672693], "isController": false}, {"data": ["GET /breads/{pain}/", 134, 0, 0.0, 251.2313432835821, 45, 510, 242.5, 423.5, 446.5, 504.7500000000001, 1.159249775070939, 17.799345232044605, 0.21219738660547444], "isController": false}, {"data": ["GET / (accueil)", 49, 0, 0.0, 549.9591836734694, 191, 964, 532.0, 873.0, 896.0, 964.0, 0.42808593169845277, 14.502247041620437, 0.07232311150764877], "isController": false}, {"data": ["GET /blog/{article}/", 79, 0, 0.0, 329.55696202531635, 67, 756, 309.0, 559.0, 629.0, 756.0, 0.6618688159250664, 13.026230544512773, 0.12483675822518621], "isController": false}, {"data": ["GET /blog/", 138, 0, 0.0, 454.2971014492753, 85, 976, 434.0, 788.5, 875.05, 972.8799999999999, 1.165757150821943, 24.88390605729105, 0.20264137973272062], "isController": false}, {"data": ["GET /search/?q=", 134, 0, 0.0, 353.6194029850746, 68, 930, 331.0, 609.0, 722.25, 904.4500000000004, 1.1261639829226477, 20.203200966168858, 0.20759380672840957], "isController": false}, {"data": ["GET /locations/", 60, 0, 0.0, 303.00000000000017, 131, 620, 288.5, 481.19999999999993, 589.6499999999997, 620.0, 0.5249343832020997, 10.463828740157481, 0.0938115157480315], "isController": false}]}, function(index, item){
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
    createTable($("#errorsTable"), {"supportsControllersDiscrimination": false, "titles": ["Type of error", "Number of errors", "% in errors", "% in all samples"], "items": []}, function(index, item){
        switch(index){
            case 2:
            case 3:
                item = item.toFixed(2) + '%';
                break;
        }
        return item;
    }, [[1, 1]]);

        // Create top5 errors by sampler
    createTable($("#top5ErrorsBySamplerTable"), {"supportsControllersDiscrimination": false, "overall": {"data": ["Total", 846, 0, "", "", "", "", "", "", "", "", "", ""], "isController": false}, "titles": ["Sample", "#Samples", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors"], "items": [{"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}]}, function(index, item){
        return item;
    }, [[0, 0]], 0);

});
