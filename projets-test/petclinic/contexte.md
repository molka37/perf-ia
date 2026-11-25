Application : Spring PetClinic REST (Java 17+, Spring Boot, Spring Data JPA, base H2 en mémoire).
Clinique vétérinaire : propriétaires (owners), animaux (pets), vétérinaires (vets) avec spécialités,
visites, types d'animaux (pettypes). Les contrôleurs REST (package rest.controller) appellent un
service ClinicService, qui interroge la base via des dépôts JPA. Toutes les requêtes du test sont
des lectures (GET).
