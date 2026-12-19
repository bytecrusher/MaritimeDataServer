<?php

function mds_write_config(string $path, array $data): void
{
    $json = json_encode($data, JSON_PRETTY_PRINT | JSON_THROW_ON_ERROR);
    $directory = realpath(dirname($path));
    if (!$directory || !is_writable($directory) || is_link($path)) {
        throw new RuntimeException('Invalid config destination.');
    }

    // Write privately in the same directory so readers never see partial JSON.
    $tmp = tempnam($directory, '.mds-config-');
    if ($tmp === false) {
        throw new RuntimeException('Cannot create temporary configuration.');
    }
    try {
        if (dirname($tmp) !== $directory || !chmod($tmp, 0600)
            || file_put_contents($tmp, $json) !== strlen($json) || !rename($tmp, $path)) {
            throw new RuntimeException('Cannot save configuration.');
        }
    } finally {
        if (is_file($tmp)) {
            unlink($tmp);
        }
    }
}
