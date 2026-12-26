<?php
declare(strict_types=1);

// Both parts point to the existing page. Following the link alone never opts anyone in.
function dropConfirmation(string $key): array {
    $url = SITE.'/cookie-drop/#confirm/'.$key;
    $text = <<<TEXT
The Toronto Cookie Drop

Confirm your email to get new flavours, local favourites and prices from GTA bakeries every Thursday.

Open this link and select “Confirm subscription” on the next page:
{$url}

This link expires in 24 hours.

Didn’t sign up? Ignore this email. You can unsubscribe using the link in any newsletter.

Toronto Cookies
TEXT;
    $text .= "\n".ADDRESS."\n".SENDER;

    $html = <<<'HTML'
<!doctype html>
<html lang="en-CA">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Confirm your Toronto Cookie Drop subscription</title>
<style>
@media only screen and (max-width:480px) {
  .outer {padding:16px 10px !important}
  .brand {padding:32px 0 !important}
  .inset {padding-left:18px !important;padding-right:18px !important}
  .title {font-size:30px !important;line-height:36px !important}
  .action {font-size:16px !important;padding:16px 18px !important}
}
</style>
</head>
<body style="margin:0;padding:0;background:#ffe5eb">
<div style="display:none;max-height:0;overflow:hidden;mso-hide:all">One more step to get Thursday’s Cookie Drop. Your link is valid for 24 hours.</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#ffe5eb">
<tr><td class="outer" align="center" style="padding:42px 28px">
<!--[if mso]><table role="presentation" width="600" cellpadding="0" cellspacing="0"><tr><td><![endif]-->
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#fffcf7" style="max-width:600px;border:1px solid #ffa6ba;border-radius:16px;font-family:Poppins,'Trebuchet MS',Arial,sans-serif;color:#39180d;text-align:center">
<tr><td class="brand" align="center" style="padding:56px 0 50px">
<img src="{{site}}/assets/drop-logo.png" alt="Toronto Cookies" width="220" style="display:block;width:220px;max-width:74%;height:auto;color:#c60047;font-size:22px;font-weight:bold">
</td></tr>
<tr><td class="inset" align="center" style="padding:0 32px">
<img src="{{site}}/assets/drop-hero.jpg" alt="" width="534" style="display:block;width:100%;max-width:534px;height:auto;border-radius:15px">
</td></tr>
<tr><td class="inset" align="center" style="padding:46px 52px 0">
<p style="margin:0 0 20px;color:#be0043;font-size:14px;line-height:21px;letter-spacing:3px;font-weight:700">EVERY THURSDAY</p>
<h1 class="title" style="margin:0 0 20px;font-family:Poppins,'Arial Black',Arial,sans-serif;font-size:38px;line-height:45px;letter-spacing:-1px;font-weight:900">The Toronto Cookie Drop</h1>
<p style="margin:0;font-size:18px;line-height:28px">Confirm your email to get new flavours, local favourites and prices from GTA bakeries every Thursday.</p>
</td></tr>
<tr><td class="inset" align="center" style="padding:34px 32px 0">
<table role="presentation" cellpadding="0" cellspacing="0" border="0" align="center">
<tr><td align="center" bgcolor="#c60047" style="border-radius:50px;mso-padding-alt:18px 38px">
<a class="action" href="{{url}}" style="display:inline-block;padding:18px 38px;color:#ffffff;font:700 19px/24px Poppins,Arial,sans-serif;text-decoration:none;border-radius:50px">Confirm subscription →</a>
</td></tr></table>
<p style="margin:22px 0 0;font-size:15px;line-height:23px">Select “Confirm subscription” on the next page.<br>This link expires in 24 hours.</p>
</td></tr>
<tr><td class="inset" align="center" style="padding:36px 58px 42px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
<tr><td align="center" style="border-top:1px solid #ffa6ba;padding-top:28px">
<p style="margin:0 0 10px;font-size:18px;line-height:24px;font-weight:700">Didn’t sign up?</p>
<p style="margin:0 0 24px;font-size:15px;line-height:23px">Ignore this email. You can unsubscribe using the link in any newsletter.</p>
<p style="margin:0;font-size:14px;line-height:22px;color:#684c45;overflow-wrap:anywhere">Toronto Cookies<br>{{address}}<br><a href="mailto:{{sender}}" style="color:#be0043;font-weight:bold;text-decoration:none">{{sender}}</a></p>
</td></tr></table>
</td></tr></table>
<!--[if mso]></td></tr></table><![endif]-->
</td></tr></table>
</body>
</html>
HTML;
    $escape = static function ($value) {
        return htmlspecialchars($value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
    };
    return [$text, strtr($html, [
        '{{url}}' => $escape($url), '{{site}}' => $escape(SITE),
        '{{address}}' => nl2br($escape(ADDRESS)), '{{sender}}' => $escape(SENDER)
    ])];
}

function dropAlternatives(string $text, string $html, string $boundary): string {
    $message = '';
    foreach (['plain' => $text, 'html' => $html] as $type => $part) {
        $message .= "--{$boundary}\r\nContent-Type: text/{$type}; charset=UTF-8\r\n"
            ."Content-Transfer-Encoding: base64\r\n\r\n"
            .chunk_split(base64_encode($part), 76, "\r\n");
    }
    return $message."--{$boundary}--\r\n";
}
