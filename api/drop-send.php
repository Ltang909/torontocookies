<?php
// Manual, owner-only Hostinger CLI. No HTTP dispatch and no scheduled broadcasts.
if(PHP_SAPI!=='cli'){http_response_code(404);exit;}
require __DIR__.'/drop.php';
$root=dirname(__DIR__);
$issue=json_decode(file_get_contents($root.'/assets/drop.json'),true,512,JSON_THROW_ON_ERROR);
$list=file_get_contents($root.'/assets/listings.js');
$catalog=json_decode(substr(trim($list),strlen('window.catalog='),-1),true,512,JSON_THROW_ON_ERROR);
$date=$issue['date'];
if(!preg_match('/^\d{4}-\d{2}-\d{2}$/D',$date))exit(1);
$campaign='?utm_source=cookie_drop&utm_medium=email&utm_campaign='.$date;
$body="THE TORONTO COOKIE DROP | ".$date."\n\n".$issue['intro']."\n";
foreach($issue['picks'] as [$label,$key,$note]){
 $pos=array_search($key,array_column($catalog['items'],6),true);
 if($pos===false||!empty($catalog['availability'][$key]))throw new RuntimeException('Review missing or unavailable pick');
 [$shop,$flavour,$price,$unit]=$catalog['items'][$pos];
 $body.="\n".$label."\n".$catalog['brands'][$shop][0]." | ".$flavour." | ".($price?'$'.number_format($price,2).' '.$unit:'Check menu')."\n".$note."\n".SITE.'/'.$campaign.'&cookie='.rawurlencode($key)."\n";
}
$body.="\n".$issue['label']."\n".SITE.$issue['link'].$campaign."\n\nPrices in CAD before delivery. Confirm stock with the bakery.\nToronto Cookies | ".ADDRESS." | ".SENDER."\nUnsubscribe: ".SITE."/cookie-drop/#unsubscribe/";
if(($argv[1]??'')==='preview'){echo $issue['subject']."\n\n".$body."[private link]\n";exit;}
if(!LIVE||!ADDRESS||basename($root)!=='public_html'||($argv[1]??'')!=='send'||($argv[2]??'')!==$date||$date!==(new DateTimeImmutable('now',new DateTimeZone('America/Toronto')))->format('Y-m-d'))exit(1);
$db=dbOpen(false);
$db->exec('CREATE TABLE IF NOT EXISTS delivery(member INTEGER,issue TEXT,state TEXT,stamp INTEGER,PRIMARY KEY(member,issue))');
$ids=run("SELECT id FROM members WHERE status='active' ORDER BY id")->fetchAll(PDO::FETCH_COLUMN);
$sent=0;
foreach($ids as $id){
 $db->exec('BEGIN IMMEDIATE');
 $email=run("SELECT email FROM members WHERE id=? AND status='active'",$id)->fetchColumn();
 if(!$email||run('INSERT OR IGNORE INTO delivery VALUES(?,?,?,?)',$id,$date,'reserved',time())->rowCount()!==1){$db->exec('COMMIT');continue;}
 $key=keyDrop();
 run('INSERT INTO links VALUES(?,?,?,?)',hash('sha256',$key),$id,$date,time());
 $db->exec('COMMIT');
 if(!run("SELECT id FROM members WHERE id=? AND status='active'",$id)->fetchColumn())continue;
 $ok=sendDrop($email,$issue['subject'],$body.$key);
 run('UPDATE delivery SET state=? WHERE member=? AND issue=?',$ok?'accepted':'failed',$id,$date);
 if(!$ok){fwrite(STDERR,"Mail transport failed. Review delivery ledger.\n");exit(1);}
 if(++$sent>=25)break;
 sleep(2);
}
echo $sent." accepted by mail transport.\n";
