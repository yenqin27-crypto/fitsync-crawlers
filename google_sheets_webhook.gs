/**
 * FitSync 問題反饋自動寫入 Google Sheets (可隨時下載為 Excel .xlsx)
 * 使用步驟：
 * 1. 開啟一個新的 Google 試算表，第一列標題填入：時間 | 分類 | 信箱 | 反饋內容
 * 2. 點擊上方「擴充功能」→「Apps Script」
 * 3. 貼上此程式碼並儲存，點右上角「部署」→「新增部署作業」→ 類型選「網頁應用程式」
 * 4. 誰可以存取選「所有人」，部署後複製網址，貼到 index.html 的 CONFIG.GOOGLE_SHEET_WEBHOOK 即可！
 */
function doPost(e) {
  var sheet = SpreadsheetApp.getActiveSpreadsheet().getActiveSheet();
  var data = JSON.parse(e.postData.contents);
  sheet.appendRow([
    new Date().toLocaleString('zh-TW', { timeZone: 'Asia/Taipei' }),
    data.category || '一般反饋',
    data.contact_email || '',
    data.content || ''
  ]);
  return ContentService
    .createTextOutput(JSON.stringify({ status: 'ok' }))
    .setMimeType(ContentService.MimeType.JSON);
}
