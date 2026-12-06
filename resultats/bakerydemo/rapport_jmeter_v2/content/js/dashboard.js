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

    var data = {"OkPercent": 98.65047233468286, "KoPercent": 1.349527665317139};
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
    createTable($("#apdexTable"), {"supportsControllersDiscrimination": true, "overall": {"data": [0.7516869095816464, 500, 1500, "Total"], "isController": false}, "titles": ["Apdex", "T (Toleration threshold)", "F (Frustration threshold)", "Label"], "items": [{"data": [0.6886792452830188, 500, 1500, "GET /breads/"], "isController": false}, {"data": [0.68, 500, 1500, "GET /api/v2/pages/ (blog)"], "isController": false}, {"data": [0.9824561403508771, 500, 1500, "GET /api/v2/images/"], "isController": false}, {"data": [0.6904761904761905, 500, 1500, "GET /locations/{boulangerie}/"], "isController": false}, {"data": [0.7, 500, 1500, "GET /breads/{pain}/"], "isController": false}, {"data": [0.6916666666666667, 500, 1500, "GET / (accueil)"], "isController": false}, {"data": [0.875, 500, 1500, "GET /blog/{article}/"], "isController": false}, {"data": [0.6082474226804123, 500, 1500, "GET /blog/"], "isController": false}, {"data": [0.8867924528301887, 500, 1500, "GET /locations/"], "isController": false}, {"data": [0.827433628318584, 500, 1500, "GET /search/?q="], "isController": false}]}, function(index, item){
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
    createTable($("#statisticsTable"), {"supportsControllersDiscrimination": true, "overall": {"data": ["Total", 741, 10, 1.349527665317139, 500.22672064777356, 51, 1302, 477.0, 851.0, 938.9, 1086.7800000000016, 6.2184775220080395, 130.7161863728485, 1.1426734365690117], "isController": false}, "titles": ["Label", "#Samples", "FAIL", "Error %", "Average", "Min", "Max", "Median", "90th pct", "95th pct", "99th pct", "Transactions/s", "Received", "Sent"], "items": [{"data": ["GET /breads/", 53, 0, 0.0, 567.3207547169811, 116, 1022, 607.0, 871.4, 891.5999999999999, 1022.0, 0.4490041426985996, 13.011035084272994, 0.08199587371546692], "isController": false}, {"data": ["GET /api/v2/pages/ (blog)", 75, 0, 0.0, 581.4400000000002, 133, 991, 557.0, 870.8, 931.6, 991.0, 0.6416782881734414, 22.144793970469966, 0.13410073600499653], "isController": false}, {"data": ["GET /api/v2/images/", 57, 0, 0.0, 258.4035087719299, 51, 560, 237.0, 445.80000000000007, 486.09999999999957, 560.0, 0.4978035509986638, 3.461290315537584, 0.09090748441088879], "isController": false}, {"data": ["GET /locations/{boulangerie}/", 42, 10, 23.80952380952381, 271.54761904761915, 67, 657, 230.0, 544.7, 603.2500000000001, 657.0, 0.38725738785671476, 6.84561713383431, 0.0718183808953022], "isController": false}, {"data": ["GET /breads/{pain}/", 135, 0, 0.0, 553.548148148148, 94, 1049, 558.0, 827.0, 934.3999999999994, 1038.9199999999996, 1.1706048124864514, 18.2557531026447, 0.2146616897897247], "isController": false}, {"data": ["GET / (accueil)", 60, 0, 0.0, 591.7166666666669, 132, 1206, 593.0, 840.9, 1007.9, 1206.0, 0.5268287543134105, 17.847353014777546, 0.08900524853146485], "isController": false}, {"data": ["GET /blog/{article}/", 56, 0, 0.0, 391.1964285714285, 71, 877, 364.0, 651.2000000000002, 807.7499999999999, 877.0, 0.47159086124281036, 9.132492228751042, 0.08895783946120744], "isController": false}, {"data": ["GET /blog/", 97, 0, 0.0, 702.8144329896904, 204, 1302, 717.0, 1016.4, 1067.0999999999997, 1302.0, 0.8358322131458312, 17.813674042670527, 0.14529114642574018], "isController": false}, {"data": ["GET /locations/", 53, 0, 0.0, 371.13207547169816, 109, 807, 345.0, 598.0, 705.8, 807.0, 0.4538098622301758, 9.046061433439792, 0.08110078592590056], "isController": false}, {"data": ["GET /search/?q=", 113, 0, 0.0, 450.2300884955753, 92, 1179, 406.0, 882.4000000000001, 981.3, 1173.54, 0.9592692575425729, 16.699568594118745, 0.1767624715614866], "isController": false}]}, function(index, item){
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
    createTable($("#errorsTable"), {"supportsControllersDiscrimination": false, "titles": ["Type of error", "Number of errors", "% in errors", "% in all samples"], "items": [{"data": ["500/Internal Server Error", 10, 100.0, 1.349527665317139], "isController": false}]}, function(index, item){
        switch(index){
            case 2:
            case 3:
                item = item.toFixed(2) + '%';
                break;
        }
        return item;
    }, [[1, 1]]);

        // Create top5 errors by sampler
    createTable($("#top5ErrorsBySamplerTable"), {"supportsControllersDiscrimination": false, "overall": {"data": ["Total", 741, 10, "500/Internal Server Error", 10, "", "", "", "", "", "", "", ""], "isController": false}, "titles": ["Sample", "#Samples", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors"], "items": [{"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": ["GET /locations/{boulangerie}/", 42, 10, "500/Internal Server Error", 10, "", "", "", "", "", "", "", ""], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}]}, function(index, item){
        return item;
    }, [[0, 0]], 0);

});
