'use strict';
const fs = require('fs');
const path = require('path');
const inventory = JSON.parse(fs.readFileSync(path.join(__dirname, 'MASTER-INVENTORY.json'), 'utf8'));
const original = JSON.parse(fs.readFileSync(path.join(__dirname, 'ORIGINAL-ASSETS.json'), 'utf8'));
const template = fs.readFileSync(path.join(__dirname, 'REVIEW.template.html'), 'utf8');
const embedded = JSON.stringify({ sets: inventory.sets, brands: original.brands, unmatchedVisualArchiveMembers: inventory.unmatchedVisualArchiveMembers }).replace(/</g, '\\u003c');
fs.writeFileSync(path.join(__dirname, 'REVIEW.html'), template.replace('/* INVENTORY_DATA */', `const inventory = ${embedded};`));
