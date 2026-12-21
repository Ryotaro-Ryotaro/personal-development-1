/**
 * Studia のメールの中継（Google Apps Script のウェブアプリ）。
 *
 * Django（Render）から HTTPS で頼まれたメールを、このスクリプトを置いた Google アカウントの Gmail から送る。
 * Render の無料プランは SMTP を通さないため（docs/decisions/0014-mail-via-apps-script.md）。
 * 置き方は docs/setup.md の 7-7。
 *
 * - 合言葉は、スクリプトのプロパティ STUDIA_MAIL_SECRET に入れる（このファイルには書かない）。
 *   Render の環境変数 APPS_SCRIPT_MAIL_SECRET と同じ値にする
 * - 1 回に送れる宛先は 5 件まで（合言葉がもれたときに、たくさん送られないようにする）
 * - Gmail（個人のアカウント）から送れるのは、1 日 100 件ほどまで
 */

var MAX_RECIPIENTS = 5;

function doPost(e) {
  var data;
  try {
    data = JSON.parse(e.postData.contents);
  } catch (error) {
    return reply_({ ok: false, error: 'bad_request' });
  }

  var secret = PropertiesService.getScriptProperties().getProperty('STUDIA_MAIL_SECRET');
  if (!secret || data.secret !== secret) {
    return reply_({ ok: false, error: 'forbidden' });
  }

  var to = data.to || [];
  var cc = data.cc || [];
  var bcc = data.bcc || [];
  if (!to.length || !data.subject || !data.body) {
    return reply_({ ok: false, error: 'bad_request' });
  }
  if (to.length + cc.length + bcc.length > MAX_RECIPIENTS) {
    return reply_({ ok: false, error: 'too_many_recipients' });
  }
  if (MailApp.getRemainingDailyQuota() < to.length + cc.length + bcc.length) {
    return reply_({ ok: false, error: 'daily_quota_exceeded' });
  }

  var options = {
    to: to.join(','),
    subject: data.subject,
    body: data.body,
    name: data.name || 'Studia',
  };
  if (cc.length) options.cc = cc.join(',');
  if (bcc.length) options.bcc = bcc.join(',');
  MailApp.sendEmail(options);
  return reply_({ ok: true });
}

/**
 * 置いたときに 1 回だけ、エディタで実行する。
 * Gmail で送る許可を求められるので許可すると、自分あてに試しのメールが届く。
 */
function sendTestMail() {
  var me = Session.getEffectiveUser().getEmail();
  MailApp.sendEmail({
    to: me,
    subject: '【Studia】メールの中継の試し',
    body: 'Apps Script から送れました。',
    name: 'Studia',
  });
  Logger.log('送りました。残りの件数（今日）: ' + MailApp.getRemainingDailyQuota());
}

function reply_(value) {
  var output = ContentService.createTextOutput(JSON.stringify(value));
  return output.setMimeType(ContentService.MimeType.JSON);
}
