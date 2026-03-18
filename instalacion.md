# Guia de instalación de las dependencias
#### Posiblemente algunos elementos se pasaran de Docker

### MYSQL WorkBench

Página donde se descarga la versión de WB:
-https://downloads.mysql.com/archives/workbench/
-product version 8.0.42

Posteriormente, se requiere modificar los siguientes elementos para que funcione libssh:

`cd /usr/lib64/mysql-workbench
sudo cp /usr/lib64/libssh.so.4.10.1 /usr/lib64/mysql-workbench
sudo chmod 644 libssh.so.4.10.1
sudo ln -s libssh.so.4.10.1 libssh.so.4 --force`


