<?php
// LodgeOSINT waitlist capture — lodgeosint.com
// Drop this file in /home/admin/domains/lodgeosint.com/public_html/ next to index.html
// Emails append to waitlist.txt ONE DIRECTORY ABOVE the web root (not
// web-servable), mode 600 so only the site user can read it.

if ($_SERVER['REQUEST_METHOD'] !== 'POST') { http_response_code(405); exit; }

$email = filter_var($_POST['email'] ?? '', FILTER_VALIDATE_EMAIL);
if (!$email) { http_response_code(422); echo 'invalid email'; exit; }

// public_html/../waitlist.txt = domains/lodgeosint.com/waitlist.txt (outside docroot)
$file = dirname(__DIR__) . '/waitlist.txt';
$line = date('c') . ' ' . $email . ' ' . ($_SERVER['REMOTE_ADDR'] ?? '') . PHP_EOL;
file_put_contents($file, $line, FILE_APPEND | LOCK_EX);
chmod($file, 0600);

http_response_code(200);
echo 'ok';
