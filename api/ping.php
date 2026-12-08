<?php
// TEMPORARY diagnostic for the order mailer. Remove before merging to main.
header('Content-Type: text/plain');
header('X-Robots-Tag: noindex');
echo 'php ' . PHP_VERSION . "\n";
echo 'mbstring ' . (extension_loaded('mbstring') ? 'yes' : 'no') . "\n";
echo 'mail ' . (function_exists('mail') ? 'yes' : 'no') . "\n";
