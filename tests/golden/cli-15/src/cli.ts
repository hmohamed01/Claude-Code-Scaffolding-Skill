import { Command } from 'commander';
import chalk from 'chalk';

const program = new Command();

program
  .name('cli-15')
  .description('CLI tool')
  .version('0.1.0');

program
  .command('hello')
  .description('Say hello')
  .argument('[name]', 'Name to greet', 'World')
  .action((name) => {
    console.log(chalk.green(`Hello, ${name}!`));
  });

program.parse();
