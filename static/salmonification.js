const walker = document.createTreeWalker(
    document.body,
    NodeFilter.SHOW_TEXT
);

const nodes = [];

while (walker.nextNode()) {
    nodes.push(walker.currentNode);
}

for (const node of nodes) {
    if (node.parentElement.closest("script, style, .salmon")) {
        continue;
    }

    if (!/salmon/i.test(node.textContent)) {
        continue;
    }

    const span = document.createElement("span");

    span.innerHTML = node.textContent.replace(
        /salmon/gi,
        '<span class="salmon">$&</span>'
    );

    node.replaceWith(span);
}