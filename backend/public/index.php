<?php

declare(strict_types=1);

require __DIR__ . '/../vendor/autoload.php';

use App\Application;
use App\Config;
use App\Http\Request;

(new Application(Config::fromEnv()))->handle(Request::fromGlobals())->send();
