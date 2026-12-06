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

    var data = {"OkPercent": 98.18652849740933, "KoPercent": 1.8134715025906736};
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
    createTable($("#apdexTable"), {"supportsControllersDiscrimination": true, "overall": {"data": [0.9788428324697754, 500, 1500, "Total"], "isController": false}, "titles": ["Apdex", "T (Toleration threshold)", "F (Frustration threshold)", "Label"], "items": [{"data": [1.0, 500, 1500, "GET /api/v2/images/"], "isController": false}, {"data": [0.99, 500, 1500, "GET /breads/"], "isController": false}, {"data": [0.9946236559139785, 500, 1500, "GET /api/v2/pages/ (blog)"], "isController": false}, {"data": [0.7307692307692307, 500, 1500, "GET /locations/{boulangerie}/"], "isController": false}, {"data": [1.0, 500, 1500, "GET / (accueil)"], "isController": false}, {"data": [0.994413407821229, 500, 1500, "GET /breads/{pain}/"], "isController": false}, {"data": [1.0, 500, 1500, "GET /blog/{article}/"], "isController": false}, {"data": [0.9970588235294118, 500, 1500, "GET /blog/"], "isController": false}, {"data": [1.0, 500, 1500, "GET /locations/"], "isController": false}, {"data": [0.9972067039106145, 500, 1500, "GET /search/?q="], "isController": false}]}, function(index, item){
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
    createTable($("#statisticsTable"), {"supportsControllersDiscrimination": true, "overall": {"data": ["Total", 1158, 21, 1.8134715025906736, 65.52072538860108, 9, 648, 48.0, 110.10000000000014, 151.04999999999995, 327.0200000000018, 9.715661680188607, 204.1230210002601, 1.7768441168018863], "isController": false}, "titles": ["Label", "#Samples", "FAIL", "Error %", "Average", "Min", "Max", "Median", "90th pct", "95th pct", "99th pct", "Transactions/s", "Received", "Sent"], "items": [{"data": ["GET /api/v2/images/", 85, 0, 0.0, 36.717647058823516, 17, 153, 27.0, 71.60000000000008, 100.20000000000002, 153.0, 0.7153136018985264, 4.973664888200692, 0.13062855815920357], "isController": false}, {"data": ["GET /breads/", 100, 0, 0.0, 73.12999999999997, 34, 613, 52.5, 106.9, 160.89999999999975, 612.5299999999997, 0.8582217645039478, 24.869154705200824, 0.15672604488499828], "isController": false}, {"data": ["GET /api/v2/pages/ (blog)", 93, 0, 0.0, 71.6774193548387, 35, 524, 55.0, 119.60000000000001, 138.2, 524.0, 0.816269210851992, 28.17005629130717, 0.17058751086164675], "isController": false}, {"data": ["GET /locations/{boulangerie}/", 78, 21, 26.923076923076923, 30.46153846153846, 9, 97, 26.0, 54.300000000000026, 72.34999999999998, 97.0, 0.6817407112828088, 11.633549481920761, 0.12617051274767727], "isController": false}, {"data": ["GET / (accueil)", 95, 0, 0.0, 76.38947368421056, 43, 352, 60.0, 127.4, 144.2, 352.0, 0.8138369413437733, 27.570315913296383, 0.13749393637936796], "isController": false}, {"data": ["GET /breads/{pain}/", 179, 0, 0.0, 76.74301675977658, 29, 632, 43.0, 154.0, 252.0, 630.4, 1.5372856173618803, 23.8693667526559, 0.2813805672927456], "isController": false}, {"data": ["GET /blog/{article}/", 85, 0, 0.0, 46.6941176470588, 23, 288, 38.0, 75.80000000000001, 85.20000000000002, 288.0, 0.7515938210145633, 14.65102801179118, 0.14125197293378017], "isController": false}, {"data": ["GET /blog/", 170, 0, 0.0, 80.76470588235296, 42, 648, 58.0, 130.0, 187.99999999999977, 523.7499999999986, 1.441899915182358, 30.730491942324, 0.2506427586938083], "isController": false}, {"data": ["GET /locations/", 94, 0, 0.0, 49.8723404255319, 24, 250, 37.0, 88.5, 106.5, 250.0, 0.8013640238704177, 15.97406489769821, 0.14321251598465473], "isController": false}, {"data": ["GET /search/?q=", 179, 0, 0.0, 72.71508379888269, 22, 581, 55.0, 125.0, 181.0, 388.19999999999726, 1.5440218750808672, 27.158168503786737, 0.2845425700416627], "isController": false}]}, function(index, item){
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
    createTable($("#errorsTable"), {"supportsControllersDiscrimination": false, "titles": ["Type of error", "Number of errors", "% in errors", "% in all samples"], "items": [{"data": ["500/Internal Server Error", 21, 100.0, 1.8134715025906736], "isController": false}]}, function(index, item){
        switch(index){
            case 2:
            case 3:
                item = item.toFixed(2) + '%';
                break;
        }
        return item;
    }, [[1, 1]]);

        // Create top5 errors by sampler
    createTable($("#top5ErrorsBySamplerTable"), {"supportsControllersDiscrimination": false, "overall": {"data": ["Total", 1158, 21, "500/Internal Server Error", 21, "", "", "", "", "", "", "", ""], "isController": false}, "titles": ["Sample", "#Samples", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors"], "items": [{"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": ["GET /locations/{boulangerie}/", 78, 21, "500/Internal Server Error", 21, "", "", "", "", "", "", "", ""], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}]}, function(index, item){
        return item;
    }, [[0, 0]], 0);

});
