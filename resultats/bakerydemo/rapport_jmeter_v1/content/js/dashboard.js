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
    createTable($("#apdexTable"), {"supportsControllersDiscrimination": true, "overall": {"data": [0.9010297482837528, 500, 1500, "Total"], "isController": false}, "titles": ["Apdex", "T (Toleration threshold)", "F (Frustration threshold)", "Label"], "items": [{"data": [0.85, 500, 1500, "GET /api/v2/pages/ (blog)"], "isController": false}, {"data": [0.7916666666666666, 500, 1500, "GET /breads/"], "isController": false}, {"data": [0.9920634920634921, 500, 1500, "GET /api/v2/images/"], "isController": false}, {"data": [0.9709302325581395, 500, 1500, "GET /locations/{boulangerie}/"], "isController": false}, {"data": [0.7352941176470589, 500, 1500, "GET / (accueil)"], "isController": false}, {"data": [0.9793103448275862, 500, 1500, "GET /breads/{pain}/"], "isController": false}, {"data": [0.9538461538461539, 500, 1500, "GET /blog/{article}/"], "isController": false}, {"data": [0.8171641791044776, 500, 1500, "GET /blog/"], "isController": false}, {"data": [0.9291338582677166, 500, 1500, "GET /search/?q="], "isController": false}, {"data": [0.9629629629629629, 500, 1500, "GET /locations/"], "isController": false}]}, function(index, item){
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
    createTable($("#statisticsTable"), {"supportsControllersDiscrimination": true, "overall": {"data": ["Total", 874, 0, 0.0, 321.47139588100737, 15, 1003, 303.0, 600.0, 697.5, 862.5, 7.328341564441612, 156.14482933726302, 1.3398942227472057], "isController": false}, "titles": ["Label", "#Samples", "FAIL", "Error %", "Average", "Min", "Max", "Median", "90th pct", "95th pct", "99th pct", "Transactions/s", "Received", "Sent"], "items": [{"data": ["GET /api/v2/pages/ (blog)", 60, 0, 0.0, 370.2666666666666, 32, 801, 366.0, 615.8, 696.4499999999998, 801.0, 0.5182645049278317, 17.88569271449672, 0.10830918364702732], "isController": false}, {"data": ["GET /breads/", 72, 0, 0.0, 448.9444444444444, 31, 992, 456.0, 676.7, 781.0499999999995, 992.0, 0.6095289695574142, 17.662649525075345, 0.11131046612034812], "isController": false}, {"data": ["GET /api/v2/images/", 63, 0, 0.0, 200.7777777777778, 15, 546, 194.0, 350.80000000000007, 394.0, 546.0, 0.5428273550521717, 3.774346453097132, 0.09912960487769153], "isController": false}, {"data": ["GET /locations/{boulangerie}/", 86, 0, 0.0, 222.0348837209302, 17, 683, 209.5, 444.9, 536.8499999999998, 683.0, 0.7285851046705695, 16.849738455950252, 0.13489712177113955], "isController": false}, {"data": ["GET / (accueil)", 68, 0, 0.0, 491.9117647058821, 36, 933, 506.0, 827.2, 905.3, 933.0, 0.5809334233210597, 19.680254350593323, 0.09814597874467122], "isController": false}, {"data": ["GET /breads/{pain}/", 145, 0, 0.0, 239.551724137931, 15, 626, 238.0, 406.8, 485.8999999999999, 608.5199999999998, 1.272231142463566, 19.505313552880946, 0.23352227610925394], "isController": false}, {"data": ["GET /blog/{article}/", 65, 0, 0.0, 312.93846153846147, 22, 586, 334.0, 491.59999999999997, 530.1999999999999, 586.0, 0.5812497764423937, 11.309368866138175, 0.10935110728082412], "isController": false}, {"data": ["GET /blog/", 134, 0, 0.0, 402.8358208955222, 25, 1003, 395.5, 738.0, 777.0, 966.2500000000006, 1.1470442211227336, 24.48446541533273, 0.1993885462498502], "isController": false}, {"data": ["GET /search/?q=", 127, 0, 0.0, 308.3937007874016, 26, 679, 289.0, 529.4000000000001, 583.5999999999999, 665.8399999999999, 1.0689965741605851, 19.445465918369067, 0.19704199125863825], "isController": false}, {"data": ["GET /locations/", 54, 0, 0.0, 240.925925925926, 21, 593, 226.5, 429.0, 517.5, 593.0, 0.48115477145148355, 9.59114374498797, 0.08598762028869286], "isController": false}]}, function(index, item){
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
    createTable($("#top5ErrorsBySamplerTable"), {"supportsControllersDiscrimination": false, "overall": {"data": ["Total", 874, 0, "", "", "", "", "", "", "", "", "", ""], "isController": false}, "titles": ["Sample", "#Samples", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors"], "items": [{"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}]}, function(index, item){
        return item;
    }, [[0, 0]], 0);

});
