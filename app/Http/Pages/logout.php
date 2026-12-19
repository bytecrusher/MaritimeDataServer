<?php
require_once dirname(__DIR__, 3) . "/bootstrap/app.php";
mds_start_session();
session_destroy();
unset($_SESSION['userId']);

//Remove Cookies
mds_clear_remember_login_cookies();
require_once dirname(__DIR__, 3) . "/app/Infrastructure/Database/dbConfig.func.php";
require_once dirname(__DIR__, 3) . "/app/Application/myFunctions.func.php";

include_once dirname(__DIR__, 3) . "/app/Presentation/Common/header.inc.php";
?>

<div class="container main-container">
<?php echo htmlspecialchars(mds_t('logout.success'), ENT_QUOTES, 'UTF-8'); ?> <a href="login.php"><?php echo htmlspecialchars(mds_t('logout.back'), ENT_QUOTES, 'UTF-8'); ?></a>
</div>
<?php
include_once dirname(__DIR__, 3) . "/app/Presentation/Common/footer.inc.php";
?>
