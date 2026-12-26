<?php
declare(strict_types=1);
ini_set('display_errors','0');
umask(0077);
const SENDER='orders@torontocookies.ca';
const CONSENT='Yes, email me the Toronto Cookie Drop every Thursday with new cookies, popular picks and offers from Toronto Cookies. I can unsubscribe anytime.';
const ADDRESS='';
const LIVE=false;
const SITE='https://torontocookies.ca';
function reply($message,$code=200,$extra=[]){
 http_response_code($code);
 echo json_encode(['message'=>$message]+$extra);
 exit;
}
function dbOpen($stage){
 $root=dirname(__DIR__);
 $base=basename($root)==='staging'?dirname($root):$root;
 $dir=dirname($base).'/tc-drop-private';
 if(!is_dir($dir)&&!@mkdir($dir,0700)&&!is_dir($dir))throw new RuntimeException('storage');
 if(!realpath($dir)||strpos(realpath($dir).'/',realpath($base).'/')===0)throw new RuntimeException('path');
 $db=new PDO('sqlite:'.$dir.'/'.($stage?'test':'subscribers').'.sqlite',null,null,[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
 $db->exec("PRAGMA busy_timeout=5000;
 CREATE TABLE IF NOT EXISTS members(id INTEGER PRIMARY KEY,email TEXT UNIQUE NOT NULL,status TEXT NOT NULL CHECK(status IN ('pending','active','off')),requested INTEGER,confirmed INTEGER,stopped INTEGER,proof TEXT,expires INTEGER);
 CREATE TABLE IF NOT EXISTS history(member INTEGER,action TEXT,stamp INTEGER,terms TEXT);
 CREATE TABLE IF NOT EXISTS links(proof TEXT PRIMARY KEY,member INTEGER,issue TEXT,stamp INTEGER,UNIQUE(member,issue));
 CREATE TABLE IF NOT EXISTS limits(bucket TEXT PRIMARY KEY,hits INTEGER);");
 return $db;
}
function run($sql,...$args){global $db;$q=$db->prepare($sql);$q->execute($args);return $q;}
function finish($msg,$status=200,$extra=[]){global $db;$db->exec('COMMIT');reply($msg,$status,$extra);}
function keyDrop(){return bin2hex(random_bytes(32));}
function sendDrop($to,$title,$body){
 if(!LIVE||!ADDRESS||!filter_var($to,FILTER_VALIDATE_EMAIL)||preg_match('/[\r\n]/',$title))return false;
 return @mail($to,'=?UTF-8?B?'.base64_encode($title).'?=',$body,"From: Toronto Cookies <".SENDER.">\r\nMIME-Version: 1.0\r\nContent-Type: text/plain; charset=UTF-8",'-f'.SENDER);
}
function recordDrop($id,$action,$terms=''){run('INSERT INTO history VALUES(?,?,?,?)',$id,$action,time(),$terms);}
if(PHP_SAPI==='cli')return;
header('Content-Type: application/json');
header('Cache-Control: no-store');
header('X-Robots-Tag: noindex');
$host=$_SERVER['HTTP_HOST']??'';
$stage=$host==='staging.torontocookies.ca';
if(!$stage&&$host!=='torontocookies.ca')reply('Wrong host.',403);
if(($_SERVER['REQUEST_METHOD']??'')!=='POST')reply('Please use the signup form.',405);
if(($_SERVER['HTTP_ORIGIN']??'')!=='https://'.$host||($_SERVER['CONTENT_LENGTH']??0)>2048||!empty($_POST['website']))reply('Please use the signup form.',403);
$action=$_POST['action']??'';
$now=time();
try{
 $db=dbOpen($stage);
 if($action==='status')reply('Ready',200,['enabled'=>!$stage&&LIVE&&ADDRESS!=='','test'=>$stage,'terms'=>CONSENT,'address'=>ADDRESS]);
 if(!in_array($action,['join','confirm','unsubscribe'],true))reply('Invalid action.',400);
 $db->exec('BEGIN IMMEDIATE');
 if($action==='join'){
  if(!$stage&&(!LIVE||!ADDRESS))finish('Signups are not open yet.',503);
  $email=strtolower(trim((string)($_POST['email']??'')));
  if(!filter_var($email,FILTER_VALIDATE_EMAIL)||strlen($email)>254||($_POST['consent']??'')!=='yes')finish('Enter an email address and check the consent box.',422);
  if($stage&&!preg_match('/^test[a-z0-9]{0,20}@example\.invalid$/D',$email))finish('Test only. Use test@example.invalid.',422);
  $bucket=intdiv($now,3600);
  run('DELETE FROM limits WHERE bucket NOT LIKE ?', $bucket.'-%');
  foreach(['ip'.($_SERVER['REMOTE_ADDR']??'')=>15,'mail'.$email=>3,'all'=>150] as $key=>$max){
   $k=$bucket.'-'.hash('sha256',$key);
   run('INSERT OR IGNORE INTO limits VALUES(?,0)',$k);
   run('UPDATE limits SET hits=hits+1 WHERE bucket=?',$k);
   if(run('SELECT hits FROM limits WHERE bucket=?',$k)->fetchColumn()>$max)finish('Please try again in an hour.',429);
  }
  run("DELETE FROM history WHERE member IN (SELECT id FROM members WHERE status='pending' AND expires<? AND stopped IS NULL)",$now);
  run("DELETE FROM members WHERE status='pending' AND expires<? AND stopped IS NULL",$now);
  $msg='Check your inbox for a confirmation link. If you already subscribed, you’re all set.';
  $row=run('SELECT * FROM members WHERE email=?',$email)->fetch(PDO::FETCH_ASSOC);
  if($row&&($row['status']==='active'||($row['status']==='pending'&&$row['requested']>$now-120)))finish($msg);
  $key=keyDrop();
  run("INSERT OR IGNORE INTO members(email,status) VALUES(?,'pending')",$email);
  run("UPDATE members SET status='pending',requested=?,proof=?,expires=? WHERE email=?",$now,hash('sha256',$key),$now+86400,$email);
  $id=run('SELECT id FROM members WHERE email=?',$email)->fetchColumn();
  recordDrop($id,'requested',CONSENT.' '.ADDRESS.' '.SENDER);
  if($stage && isset($_POST['proof']) && is_string($_POST['proof']) && is_string($_POST['recipient']??null)){
   $recipient=$_POST['recipient'];
   if(!hash_equals('bcab79a3711ac0adbd3766d8d3c5eaef8a929b09d57d3437e7520f7bfd9d3ca3',hash('sha256',$_POST['proof'].':'.$recipient)))finish('Invalid request.',403);
   $db->exec("CREATE TABLE IF NOT EXISTS preview_once(id TEXT PRIMARY KEY)");
   if(!run('INSERT OR IGNORE INTO preview_once VALUES(?)','dec26-proof02')->rowCount())finish('Already processed',409);
   $db->exec('COMMIT');
   $proofBody=<<<'PROOF'
THE TORONTO COOKIE DROP | 2026-12-26

Six cookies for $28 or six singles for $30?

At The Rolling Pin, six chocolate chip cookies cost $30 if you buy them one at a time. The assorted six-pack costs $28. If your group likes a surprise, the box saves you $2.

The box
The Rolling Pin | Assorted Cookie 6 Pack | $28.00 6 pack
Check which flavours are in the mix before ordering.
https://torontocookies.ca/?cookie=the-rolling-pin-assorted-cookie-6-pack

New to the directory
Bomou Bakery | Sourdough Chocolate Chip Cookie | $3.90 each
Curious about sourdough in a cookie? Bomou sells these one at a time.
https://torontocookies.ca/?cookie=bomou-bakery-sourdough-chocolate-chip-cookie

Something fruity
Danish Pastry House | Danish Butter Cookie · Raspberry | $3.75 each
If you’re splitting a box with someone who skips chocolate, try a raspberry butter cookie on the side.
https://torontocookies.ca/?cookie=danish-pastry-house-danish-butter-cookie-raspberry

Compare six-packs for $30 or less
https://torontocookies.ca/guides/six-cookies-toronto/

Private editorial proof. Prices before delivery. No live subscription was created.
PROOF;
   $headers="From: Toronto Cookies <".SENDER.">\r\nMIME-Version: 1.0\r\nContent-Type: text/plain; charset=UTF-8";
   $one=@mail($recipient,'[Test] Toronto Cookie Drop confirmation',"This is a private test. Confirm the sample subscription below, then use the test unsubscribe link on the page to try leaving the list.\n\nhttps://staging.torontocookies.ca/cookie-drop/#confirm/".$key."\n\nThis link expires in 24 hours. Your address is not on the public mailing list.",$headers,'-f'.SENDER);
   $two=@mail($recipient,'[Preview] Toronto Cookie Drop | Six cookies for $28?',$proofBody,$headers,'-f'.SENDER);
   reply('Proof processed',200,['confirmation'=>$one,'preview'=>$two]);
  }
  if($stage)finish('Test confirmation ready. No email sent.',200,['testKey'=>$key]);
  if(!sendDrop($email,'Confirm your Toronto Cookie Drop subscription',"Confirm your email within 24 hours to get the Thursday edition.\n\n".SITE."/cookie-drop/#confirm/".$key."\n\nIf you didn’t request this, ignore this email.\nToronto Cookies\n".ADDRESS."\n".SENDER)){
   $db->exec('ROLLBACK');reply('Email delivery failed. Try again later.',503);
  }
  finish($msg);
 }
 $key=$_POST['key']??'';
 if(!is_string($key)||!preg_match('/^[a-f0-9]{64}$/D',$key))finish('Invalid link.',400);
 $hash=hash('sha256',$key);
 if($action==='confirm'){
  $id=run("SELECT id FROM members WHERE proof=? AND expires>? AND status='pending'",$hash,$now)->fetchColumn();
  if(!$id)finish('This link expired or has already been used.',410);
  run("UPDATE members SET status='active',confirmed=?,proof=NULL,expires=NULL WHERE id=?",$now,$id);
  recordDrop($id,'confirmed');
  $total=(int)run("SELECT COUNT(*) FROM members WHERE status='active'")->fetchColumn();
  $alert=['to'=>SENDER,'subject'=>'New confirmed Cookie Drop subscriber',
          'body'=>"Someone confirmed their Toronto Cookie Drop subscription.\nActive subscribers: ".$total];
  if($stage){
   $token=keyDrop();
   run('INSERT INTO links VALUES(?,?,?,?)',hash('sha256',$token),$id,keyDrop(),$now);
   finish('Test confirmed.',200,['testStop'=>$token,'alertPreview'=>$alert]);
  }
  // Commit first so a mail failure can never undo signup or allow link replay.
  $db->exec('COMMIT');
  try{
   $accepted=sendDrop($alert['to'],$alert['subject'],$alert['body']);
   recordDrop($id,$accepted?'alert_accepted':'alert_failed');
   if(!$accepted)error_log('Cookie Drop subscriber alert was not accepted.');
  }catch(Throwable $err){error_log('Cookie Drop subscriber alert failed.');}
  reply('You’re on the list. See you Thursday!');
 }
 $id=run('SELECT member FROM links WHERE proof=?',$hash)->fetchColumn();
 if(!$id)finish('This link is invalid or already used.',410);
 run("UPDATE members SET status='off',stopped=?,proof=NULL,expires=NULL WHERE id=?",$now,$id);
 run('DELETE FROM links WHERE member=?',$id);
 recordDrop($id,'unsubscribed');
 finish('You’re unsubscribed. You won’t receive any more Cookie Drops.');
}catch(Throwable $e){if($stage&&isset($_POST['proof']))reply(get_class($e).':'.$e->getLine().':'.$e->getCode());reply('The list is temporarily unavailable.',503);}
