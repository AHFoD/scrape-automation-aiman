function scrapeNAV() {
  // URL for the API endpoint that returns fund prices
  const url = "https://www.publicmutual.com.my/api/WebApi/GetFundPriceList";
  
  try {
    // Set up the request options
    const options = {
      'method': 'post',
      'contentType': 'application/json',
      'headers': {
        'Accept': 'application/json',
        'User-Agent': 'Mozilla/5.0'
      },
      'payload': JSON.stringify({
        'fundType': 'UT',
        'searchText': ''
      })
    };

    // Fetch the data from the API
    const response = UrlFetchApp.fetch(url, options);
    const jsonData = JSON.parse(response.getContentText());
    
    // Get the active spreadsheet and sheet
    const spreadsheet = SpreadsheetApp.getActiveSpreadsheet();
    const sheet = spreadsheet.getActiveSheet();
    
    // Prepare the data array
    const data = [];
    
    // Add headers
    data.push(['Fund Name', 'NAV', 'Last Updated']);
    
    // Process the JSON data
    if (jsonData && Array.isArray(jsonData)) {
      jsonData.forEach(fund => {
        if (fund.fundName && fund.nav) {
          data.push([
            fund.fundName,
            fund.nav,
            new Date().toLocaleString()
          ]);
        }
      });
    } else {
      throw new Error('Invalid data format received from API');
    }
    
    // Clear existing content and write new data
    sheet.clear();
    sheet.getRange(1, 1, data.length, data[0].length).setValues(data);
    
    // Format the sheet
    sheet.getRange(1, 1, 1, data[0].length).setFontWeight("bold");
    sheet.autoResizeColumns(1, data[0].length);
    
    SpreadsheetApp.flush();
    Logger.log("NAV data updated successfully");
    
  } catch (error) {
    Logger.log("Error: " + error.toString());
  }
}



// Add a menu item to run the script
function onOpen() {
  const ui = SpreadsheetApp.getUi();
  ui.createMenu('NAV Automation')
    .addItem('Update NAV Data', 'scrapeNAV')
    .addToUi();
}

// Function to set up a time-based trigger to run daily
function createDailyTrigger() {
  // Delete any existing triggers
  const triggers = ScriptApp.getProjectTriggers();
  triggers.forEach(trigger => ScriptApp.deleteTrigger(trigger));
  
  // Create a new trigger to run daily
  ScriptApp.newTrigger('scrapeNAV')
    .timeBased()
    .everyDays(1)
    .atHour(9) // Set to run at 9 AM
    .create();
}
