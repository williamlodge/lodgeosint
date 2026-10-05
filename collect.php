<?php
// LodgeOSINT waitlist capture — lodgeosint.com
// Drop this file in /home/admin/domains/lodgeosint.com/public_html/ next to index.html
// Emails append to waitlist.txt in the same folder (chmod 600 after first write)

if ($_SERVER['REQUEST_METHOD'] !== 'POST') { http_response_code(405); exit; }

$email = filter_var($_POST['email'] ?? '', FILTER_VALIDATE_EMAIL);
if (!$email) { http_response_code(422); echo 'invalid email'; exit; }

$line = date('c') . ' ' . $email . ' ' . ($_SERVER['REMOTE_ADDR'] ?? '') . PHP_EOL;
file_put_contents(__DIR__ . '/waitlist.txt', $line, FILE_APPEND | LOCK_EX);

http_response_code(200);
echo 'ok';
