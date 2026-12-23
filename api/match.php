<?php
header('Cache-Control: no-store');
header('Content-Type: application/json; charset=utf-8');
header('X-Robots-Tag: noindex');
function result($data, $code=200) {
    http_response_code($code);
    echo json_encode($data, JSON_INVALID_UTF8_SUBSTITUTE);
    exit;
}
function fail($reason, $code=400) { result(['error'=>$reason],$code); }
if ($_SERVER['REQUEST_METHOD']!=='POST') fail('Please use the form.',405);
$host=$_SERVER['HTTP_HOST']??'';
$staging=$host==='staging.torontocookies.ca';
if ((!$staging && $host!=='torontocookies.ca') || ($_SERVER['HTTP_ORIGIN']??'')!=='https://'.$host) fail('Please use the form on Toronto Cookies.',403);
if (($_SERVER['CONTENT_LENGTH']??0)>16000 || !empty($_POST['website'])) fail('Please check the form.');
function field($key,$max=100,$needed=true) {
    $raw=$_POST[$key]??'';
    if (!is_string($raw)) fail('Please check the form.');
    $s=trim(preg_replace('/[[:cntrl:]]+/',' ',$raw));
    if (($needed && $s==='') || strlen($s)>$max*4 || !preg_match('//u',$s)) fail('Please check '.$key.'.');
    return $s;
}
function choice($key,$options) {
    $v=field($key);
    if (!in_array($v,$options,true)) fail('Please check '.$key.'.');
    return $v;
}
function contact() {
    $email=field('email',160);
    if (!filter_var($email,FILTER_VALIDATE_EMAIL)) fail('Enter a valid email address.');
    return ['name'=>field('name'),'email'=>$email];
}
function token() { return bin2hex(random_bytes(24)); }
function cost($key,$required) {
    $s=field($key,12,$required);
    if (!$required && $s==='') return '';
    if (!preg_match('/^[0-9]{1,7}(\.[0-9]{1,2})?$/D',$s) || (float)$s<=0) fail('Check the amount in dollars.');
    return number_format((float)$s,2,'.','');
}
function day($key) {
    $v=field($key,10);
    $d=DateTimeImmutable::createFromFormat('!Y-m-d',$v);
    if (!$d || $d->format('Y-m-d')!==$v || $v<date('Y-m-d')) fail('Choose today or a later date.');
    return $v;
}
date_default_timezone_set('America/Toronto');
$demo=($_POST['demo']??'')==='1';
$action=choice('action',['request','baker','view','offer','choose']);
$dir=sys_get_temp_dir().'/tc-market-'.substr(hash('sha256',__DIR__),0,24);
umask(0077);
if (!is_dir($dir) && !@mkdir($dir,0700) && !is_dir($dir)) fail('Storage is unavailable. Please try again.',503);
$now=time();
$rate=$dir.'/limit-'.hash('sha256',($_SERVER['REMOTE_ADDR']??'').floor($now/600));
$f=fopen($rate,'c+');
if (!$f || !flock($f,LOCK_EX)) fail('Please try again.',503);
$count=(int)stream_get_contents($f);
if ($count>=80 || ($action!=='view' && !$demo && $count>=15)) fail('Please wait a few minutes before trying again.',429);
rewind($f);fwrite($f,(string)($count+1));fclose($f);
if (random_int(0,15)===0) foreach(glob($dir.'/*') as $old) {
    if (@filemtime($old)<$now-(strpos(basename($old),'limit-')===0?1200:30*86400)) @unlink($old);
}
function notify($title,$info) {
    global $demo, $staging;
    if ($demo) return;
    $to='orders@torontocookies.ca';
    $text='';
    foreach ($info as $k=>$v) $text.=$k.' = '.$v."\n";
    if (!@mail($to,($staging?'[STAGING] ':'').$title,$text,"From: Toronto Cookies <$to>\r\nContent-Type: text/plain; charset=UTF-8",'-f'.$to)) fail('We could not send this. Please try again or email orders@torontocookies.ca.',502);
}
function saveRecord($file,$obj) {
    $tmp=$file.'.'.token();
    if (!file_put_contents($tmp,json_encode($obj),LOCK_EX) || !rename($tmp,$file)) fail('Unable to save. Please try again.',503);
}
$base='https://'.$host.'/'.($demo?'?demo=1':'');
$styleList=['Decorated','Printed logo','Classic','Other'];
if ($action==='baker') {
    $c=contact();
    $ref=bin2hex(random_bytes(8));
    $url=$base.($demo?'&':'?').'ref='.$ref;
    $info=['bakery'=>field('bakery'),'area'=>field('area',175),'work'=>field('work',500),'interest'=>field('interest'),'link'=>$url]+$c;
    notify('Baker sign-up',$info);
    result(['url'=>$url]);
}
if ($action==='request') {
    $c=contact();
    $ref=field('ref',16,false);
    if (!preg_match('/^[a-f0-9]{16}$/D',$ref)) $ref='';
    $qty=filter_var(field('quantity'),FILTER_VALIDATE_INT,['options'=>['min_range'=>1,'max_range'=>100000]]);
    if (!$qty) fail('Check the number of cookies.');
    $q=['style'=>choice('style',$styleList),'date'=>day('date'),'quantity'=>$qty,'city'=>field('city',75),'delivery'=>choice('delivery',['Pickup','Delivery','Either']),'budget'=>cost('budget',false),'details'=>field('details',900)];
    choice('consent',['yes']);
    $id=token();$owner=token();$invite=token();
    $buyer=$base.'#quotes/'.$id.'/'.$owner;
    $baker=$base.'#offer/'.$id.'/'.$invite;
    $file=$dir.'/'.$id;
    saveRecord($file,['owner'=>hash('sha256',$owner),'invite'=>hash('sha256',$invite),'demo'=>$demo,'created'=>$now,'q'=>$q,'offers'=>[],'chosen'=>null,'ref'=>$ref,'buyer'=>$c]);
    notify('New cookie request',$q+$c+['ref'=>$ref,'Private buyer link'=>$buyer,'Share with selected bakers only'=>$baker]);
    result(['buyer'=>$buyer,'baker'=>$demo?$baker:null]);
}
$id=field('id');$key=field('key');
if (!preg_match('/^[a-f0-9]{48}$/D',$id)) fail('Check your link.',404);
$file=$dir.'/'.$id;
if (!is_file($file)) fail('This link has expired or is incorrect.',404);
$lock=fopen($file.'.lock','c');
if (!$lock || !flock($lock,LOCK_EX)) fail('Please try again.',503);
touch($file.'.lock');
$r=json_decode(file_get_contents($file),true);
if (!$r || $r['demo']!==$demo || $r['created']<$now-30*86400) fail('This link has expired or is incorrect.',404);
$owner=hash_equals($r['owner'],hash('sha256',$key));
if (!$owner && !hash_equals($r['invite'],hash('sha256',$key))) fail('Check your private link.',403);
$closed=$r['chosen']!==null || $r['q']['date']<date('Y-m-d');
if ($action==='view') {
    $out=['q'=>$r['q'],'closed'=>$closed,'owner'=>$owner];
    if ($owner) {
        $out['chosen']=$r['chosen'];$out['offers']=[];
        foreach ($r['offers'] as $o) { unset($o['name'],$o['email']);$out['offers'][]=$o; }
    }
    result($out);
}
if ($closed) fail('This request is closed.');
if ($action==='offer' && !$owner) {
    $o=contact()+['bakery'=>field('bakery'),'total'=>cost('total',true),'ready'=>day('ready'),'terms'=>field('terms',750)];
    if ($o['ready']>$r['q']['date']) fail('The cookies must be ready by the requested date.');
    foreach ($r['offers'] as $prior) if (strcasecmp($prior['email'],$o['email'])===0) fail('You already sent a quote. Email us to change it.');
    if (count($r['offers'])>=12) fail('This request has enough quotes.');
    notify('Quote received. Check the baker and alert the buyer.',$o+['request'=>$id,'buyer email'=>$r['buyer']['email']]);
    $r['offers'][]=$o;
} elseif ($action==='choose' && $owner) {
    $i=field('index');
    if (!ctype_digit($i) || !isset($r['offers'][$i])) fail('Choose a quote.');
    $r['chosen']=(int)$i;
    notify('Please introduce this buyer and baker',$r['offers'][$i]+['buyer'=>$r['buyer']['name'],'buyer email'=>$r['buyer']['email'],'ref'=>$r['ref'],'request'=>$id]);
} else fail('Check your link.',403);
saveRecord($file,$r);
result(['ok'=>true]);
